"""
Code Review Agent — Flask Backend
====================================
Streams the per-dimension review checks live to the browser via SSE.
"""

import os
import json
from flask import Flask, request, Response, send_from_directory, jsonify
from flask_cors import CORS
from groq import Groq

app = Flask(__name__, static_folder="static")
CORS(app)

client = Groq(api_key=os.environ.get("GROQ_API_KEY", ""))
MODEL = "llama-3.3-70b-versatile"

DIMENSIONS = {
    "bugs": "Correctness & Bugs — logic errors, edge cases, off-by-one errors, exceptions not handled",
    "security": "Security — injection risks, unsafe eval/exec, secrets in code, unsafe deserialization",
    "performance": "Performance — unnecessary loops, inefficient data structures, repeated work",
    "style": "Style & Readability — naming, structure, PEP8-style issues, missing docstrings",
    "best_practices": "Best Practices — error handling patterns, separation of concerns, testability",
}

SEVERITY_WEIGHTS = {"critical": 4, "high": 3, "medium": 2, "low": 1, "none": 0}

SAMPLE_CODE = '''def get_user_data(user_id):
    query = "SELECT * FROM users WHERE id = " + user_id
    result = db.execute(query)
    return result

def calculate_average(numbers):
    total = 0
    for i in range(len(numbers)):
        total = total + numbers[i]
    return total / len(numbers)

password = "admin123"

def process_items(items):
    output = []
    for item in items:
        for other in items:
            if item == other:
                output.append(item)
    return output
'''


def llm_call(prompt, json_mode=True):
    messages = [
        {"role": "system", "content": "You are a precise, experienced senior software engineer doing code review."},
        {"role": "user", "content": prompt}
    ]
    kwargs = {"model": MODEL, "messages": messages, "temperature": 0.2}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    response = client.chat.completions.create(**kwargs)
    return response.choices[0].message.content


def check_dimension(code, language, dimension_desc):
    prompt = f"""Review this {language} code STRICTLY for this one dimension:

{dimension_desc}

Code:
```{language}
{code}
```

Find issues related ONLY to this dimension. Ignore other aspects.

Respond ONLY with JSON:
{{
  "severity": "critical" or "high" or "medium" or "low" or "none",
  "issues": [
    {{"line_hint": "approximate location or function name", "issue": "description", "suggestion": "how to fix it"}}
  ]
}}

If there are no issues for this dimension, use severity "none" and an empty issues list."""
    raw = llm_call(prompt)
    return json.loads(raw)


def aggregate_verdict(dimension_results):
    max_severity = "none"
    total_issues = 0
    for result in dimension_results.values():
        total_issues += len(result.get("issues", []))
        if SEVERITY_WEIGHTS.get(result["severity"], 0) > SEVERITY_WEIGHTS.get(max_severity, 0):
            max_severity = result["severity"]

    if max_severity in ("critical", "high"):
        verdict = "needs_changes"
    elif max_severity == "medium":
        verdict = "minor_revisions"
    else:
        verdict = "looks_good"

    return {"verdict": verdict, "max_severity": max_severity, "total_issues": total_issues}


def sse_event(event_type, data):
    return f"data: {json.dumps({'type': event_type, **data})}\n\n"


def run_review_stream(code, language):
    yield sse_event("status", {"message": "Starting multi-dimension review...", "lines": len(code.splitlines())})

    dimension_results = {}
    for key, desc in DIMENSIONS.items():
        label = desc.split('—')[0].strip()
        yield sse_event("checking", {"key": key, "label": label})

        try:
            result = check_dimension(code, language, desc)
        except Exception as e:
            yield sse_event("error", {"message": f"Check failed for {label}: {str(e)}"})
            continue

        dimension_results[key] = result
        yield sse_event("dimension_result", {"key": key, "label": label, **result})

    verdict = aggregate_verdict(dimension_results)
    yield sse_event("done", {"dimensions": dimension_results, "verdict": verdict})


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/sample")
def sample():
    return jsonify({"code": SAMPLE_CODE})


@app.route("/api/review", methods=["POST"])
def review():
    data = request.get_json()
    code = (data or {}).get("code", "").strip()
    language = (data or {}).get("language", "python")

    if not code:
        return jsonify({"error": "No code provided"}), 400

    return Response(run_review_stream(code, language), mimetype="text/event-stream",
                     headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.route("/api/health")
def health():
    key = os.environ.get("GROQ_API_KEY", "")
    return jsonify({"status": "ok", "api_key_set": bool(key)})


if __name__ == "__main__":
    print("\n" + "=" * 55)
    print("  Code Review Agent — Web UI")
    print("=" * 55)
    key = os.environ.get("GROQ_API_KEY", "")
    if not key:
        print("  ⚠️  GROQ_API_KEY not set!")
        print("  Get a free key at https://console.groq.com")
    else:
        print(f"  ✅ API Key detected: {key[:8]}...")
    print("  🌐 Open: http://localhost:5000")
    print("=" * 55 + "\n")
    app.run(debug=True, port=5000, threaded=True)
