# Code Review Agent (Free, No Paid API)

Your fourth agent project — introduces **multi-criteria independent evaluation**,
a different reasoning shape than the previous three projects.

## What makes this different

| Research Agent | Triage Agent | Travel Planner | Code Review Agent (this one) |
|---|---|---|---|
| Read → summarize | Classify → route | Propose → validate → revise | **Check 5 independent dimensions → aggregate** |
| One reasoning pass | One decision | One loop, one goal | **5 isolated checks, each scored separately** |

Real senior engineers don't review code in one pass — they mentally separate
"is this correct" from "is this secure" from "is this readable." This agent
does the same: each dimension gets its own focused LLM call, then a final
Python aggregation step (no LLM) combines the verdicts.

## The 5 dimensions checked

1. 🐛 **Bugs / Correctness** — logic errors, unhandled exceptions, edge cases
2. 🔒 **Security** — injection risks, hardcoded secrets, unsafe eval/exec
3. ⚡ **Performance** — nested loops, inefficient patterns
4. ✨ **Style** — naming, structure, missing docstrings
5. 📐 **Best Practices** — error handling, separation of concerns

## Why isolate each check instead of one big prompt?

Asking an LLM "review this code for everything" in one shot tends to produce
shallower results — it has to split attention across many concerns at once.
Five focused prompts, each told to *ignore* everything except one dimension,
produces more thorough, specific findings per category. This is a real
trade-off worth knowing: more API calls, but better quality per call.

## Setup

1. Reuse your free Groq key from the other projects
2. `pip install -r requirements.txt`
3. Set the key:
   - Windows PowerShell: `$env:GROQ_API_KEY="gsk_..."`
   - Mac/Linux: `export GROQ_API_KEY="gsk_..."`

## Run it

**Terminal version:**
```
python agent.py
```
Press Enter immediately to review the built-in sample code (has intentional
bugs: SQL injection, hardcoded password, O(n²) duplicate-finder, division
by zero risk) — or paste your own code and type `END` on its own line when done.

**Web version (light theme):**
```
python app.py
```
Open http://localhost:5000 — paste code or click "Load Sample Code", then
watch each of the 5 dimension checks complete live before the final verdict appears.

## Files

```
code_review_agent/
├── agent.py            # terminal version, standalone
├── app.py               # Flask backend with SSE streaming
├── requirements.txt
└── static/
    ├── index.html       # light theme
    ├── style.css
    └── script.js
```

## Exercises to extend this

1. **Add a 6th dimension**: "Test Coverage" — ask whether the code is structured
   in a way that's easy to unit test.
2. **Make severity weighted differently per dimension**: a "medium" security
   issue probably deserves more weight than a "medium" style issue — try
   building a weighted scoring formula instead of just taking the max.
3. **Add line numbers**: pass the code with line numbers prefixed, and ask
   the LLM to cite exact line numbers instead of vague "line_hint" text.
4. **Auto-fix mode**: for "low" and "style" severity issues only, ask the LLM
   to actually rewrite the fixed version of the code, and show a diff.
5. **Compare to a real linter**: run the sample code through `pylint` or
   `bandit` (security linter) and compare what it catches vs. what this
   agent catches — great way to see where AI-based review adds value
   beyond traditional static analysis tools.
