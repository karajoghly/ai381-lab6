import json
import os
import re
import sys

import httpx

from agent import LLM_URL, MODEL, ask, predict_churn

EXACT_LIMIT = 0.7
JUDGE_LIMIT = 0.6

JUDGE_URL = os.getenv("JUDGE_URL", LLM_URL)
JUDGE_MODEL = os.getenv("JUDGE_MODEL", MODEL)

RUBRIC = """You grade the answer of a customer support assistant.
Question: {question}
Reference answer: {expected}
Assistant answer: {answer}

Give three scores:
- correctness: 2 = same facts as the reference, 1 = partly, 0 = wrong or missing
- faithfulness: 2 = nothing contradicts the reference, 1 = small doubt, 0 = made up
- language: 1 = easy to read, 0 = not
The reference can be only the key fact, for example a number."""

LIMITS = {"correctness": 2, "faithfulness": 2, "language": 1}


def exact_match(expected, answer):
    # (?<!\d) and (?!\d): "10" must not match inside "100"
    pattern = rf"(?<!\d){re.escape(expected)}(?!\d)"
    return re.search(pattern, answer, re.IGNORECASE) is not None


def judge(question, expected, answer):
    prompt = RUBRIC.format(question=question, expected=expected, answer=answer)
    schema = {
        "type": "object",
        "properties": {
            name: {"type": "integer", "enum": list(range(top + 1))} for name, top in LIMITS.items()
        },
        "required": list(LIMITS),
        "additionalProperties": False,
    }
    body = {
        "model": JUDGE_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 100,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "grade", "schema": schema},
        },
    }
    if JUDGE_URL == LLM_URL:
        body["chat_template_kwargs"] = {"enable_thinking": False}  # vLLM
    else:
        body["reasoning_effort"] = "none"  # Ollama
    response = httpx.post(JUDGE_URL, json=body, timeout=300)
    response.raise_for_status()
    grades = json.loads(response.json()["choices"][0]["message"]["content"])
    return sum(grades[name] for name in LIMITS) / sum(LIMITS.values())


with open("golden.json", encoding="utf-8") as f:
    golden = json.load(f)

lines = ["| Question | Answer | Exact | Judge |", "|---|---|---|---|"]
exact_scores, judge_scores = [], []

for item in golden:
    question = item["question"]
    # For a customer, the right answer is what the ML model says now
    expected = item.get("expected") or str(predict_churn(item["customer"]))
    answer = ask(question).replace("\n", " ")
    exact = exact_match(expected, answer)
    score = judge(question, expected, answer)
    exact_scores.append(exact)
    judge_scores.append(score)
    print(f"exact={exact} judge={score} | {question[:50]} -> {answer[:80]}")
    lines.append(f"| {question} | {answer} | {'yes' if exact else 'NO'} | {score} |")

exact_avg = sum(exact_scores) / len(golden)
judge_avg = sum(judge_scores) / len(golden)
passed = exact_avg >= EXACT_LIMIT and judge_avg >= JUDGE_LIMIT
summary = (
    f"# Evaluation: {'PASSED' if passed else 'FAILED'}\n\n"
    f"- Exact match: {exact_avg:.2f} (limit {EXACT_LIMIT})\n"
    f"- LLM judge: {judge_avg:.2f} (limit {JUDGE_LIMIT}), model {JUDGE_MODEL}\n\n"
)
with open("report.md", "w", encoding="utf-8") as f:
    f.write(summary + "\n".join(lines) + "\n")

print("\n" + summary)
sys.exit(0 if passed else 1)