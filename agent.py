"""
Code Review Agent
====================
Demonstrates MULTI-CRITERIA EVALUATION -- a different agent shape than
the previous three projects. Instead of one pass/fail check, this agent
evaluates code across several INDEPENDENT dimensions and aggregates the
results into one structured report, like a senior developer reviewing a PR.

Dimensions checked:
  1. Bugs / correctness issues
  2. Security concerns
  3. Performance issues
  4. Code style / readability
  5. Best practice violations

Each dimension is checked separately (mirroring how a real reviewer mentally
separates "is this correct" from "is this readable" from "is this secure"),
then combined into one final report with an overall verdict.

Uses Groq's free API (same as the other agent projects).
"""

import os
import json
from groq import Groq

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


class CodeReviewAgent:
    """
    Demonstrates: CHECK (independently, per dimension) -> AGGREGATE -> REPORT
    """

    def __init__(self, code, language="python"):
        self.code = code
        self.language = language
        self.dimension_results = {}

    def check_dimension(self, dimension_key, dimension_desc):
        """Evaluate the code against ONE specific dimension only.
        Keeping each check isolated produces more focused, reliable results
        than asking the LLM to do everything in one giant prompt."""
        prompt = f"""Review this {self.language} code STRICTLY for this one dimension:

{dimension_desc}

Code:
```{self.language}
{self.code}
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

    def aggregate_verdict(self):
        """Combine all dimension results into one overall verdict.
        Pure Python logic -- no LLM call needed for this aggregation step."""
        max_severity = "none"
        total_issues = 0
        for result in self.dimension_results.values():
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

    def run(self):
        """Run all dimension checks, then aggregate into a final report."""
        print(f"\n{'='*70}\n🔍 CODE REVIEW AGENT — Analyzing {len(self.code.splitlines())} lines\n{'='*70}\n")

        for key, desc in DIMENSIONS.items():
            print(f"🧠 Checking: {desc.split('—')[0].strip()}...")
            result = self.check_dimension(key, desc)
            self.dimension_results[key] = result

            sev = result["severity"]
            icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵", "none": "✅"}.get(sev, "⚪")
            print(f"   {icon} Severity: {sev} — {len(result.get('issues', []))} issue(s) found")
            for issue in result.get("issues", []):
                print(f"      • [{issue.get('line_hint', '?')}] {issue['issue']}")
                print(f"        💡 Fix: {issue['suggestion']}")
            print()

        verdict = self.aggregate_verdict()

        print(f"{'='*70}\n📋 FINAL VERDICT\n{'='*70}")
        print(f"   Overall: {verdict['verdict'].replace('_', ' ').upper()}")
        print(f"   Highest severity found: {verdict['max_severity']}")
        print(f"   Total issues across all dimensions: {verdict['total_issues']}")
        print(f"{'='*70}\n")

        return {"dimensions": self.dimension_results, "verdict": verdict}


SAMPLE_CODE = '''
def get_user_data(user_id):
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

if __name__ == "__main__":
    if not os.environ.get("GROQ_API_KEY"):
        print("⚠️  Set your free Groq API key first:")
        print('    $env:GROQ_API_KEY="your_key_here"   (Windows PowerShell)')
        print("    export GROQ_API_KEY=your_key_here    (Mac/Linux)")
        print("\nGet a free key at: https://console.groq.com")
        exit(1)

    print("Paste your code below. Type 'END' on its own line when done.")
    print("(Or just press Enter immediately to review the built-in sample code with intentional bugs)\n")

    lines = []
    first_line = input()
    if first_line.strip() == "":
        code = SAMPLE_CODE
        print("Using built-in sample code...\n")
    else:
        lines.append(first_line)
        while True:
            line = input()
            if line.strip() == "END":
                break
            lines.append(line)
        code = "\n".join(lines)

    agent = CodeReviewAgent(code)
    report = agent.run()

    with open("review_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("💾 Full report saved to review_report.json")
