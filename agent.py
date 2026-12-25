import json
import re
import sys

import httpx
from guardrails import check
from retriever import search

LLM_URL = "http://localhost:8001/v1/chat/completions"
PREDICT_URL = "http://localhost:8000/predict"
MODEL = "Qwen/Qwen3-0.6B"

SYSTEM = (
    "You are a support assistant for an internet company. Answer in one short sentence. "
    "Use only the given information and copy numbers exactly."
)

TOOL = {
    "type": "function",
    "function": {
        "name": "predict_churn",
        "description": "Predict the churn probability of one customer",
        "parameters": {
            "type": "object",
            "properties": {
                "tenure_months": {"type": "integer"},
                "monthly_fee": {"type": "number"},
                "contract": {"type": "string", "enum": ["month-to-month", "one-year", "two-year"]},
                "internet_service": {"type": "string", "enum": ["fiber", "dsl", "none"]},
                "support_calls": {"type": "integer"},
            },
            "required": [
                "tenure_months",
                "monthly_fee",
                "contract",
                "internet_service",
                "support_calls",
            ],
        },
    },
}


def call_llm(messages, **extra):
    body = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": 150,
        "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
        **extra,
    }
    response = httpx.post(LLM_URL, json=body, timeout=300)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]


def predict_churn(args):
    response = httpx.post(PREDICT_URL, json=args, timeout=30)
    response.raise_for_status()
    return round(response.json()["churn_probability"] * 100, 1)


def answer_with_tool(question):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    choice = {"type": "function", "function": {"name": "predict_churn"}}
    reply = call_llm(messages, tools=[TOOL], tool_choice=choice)
    args = json.loads(reply["tool_calls"][0]["function"]["arguments"])
    percent = predict_churn(args)
    print("tool arguments:", args)
    messages[1]["content"] += f"\n\nThe ML model says: churn probability = {percent}%"
    answer = call_llm(messages)["content"].strip()
    if str(percent) not in answer:  # the LLM may not change the number of the ML model
        answer = f"Churn probability: {percent}%"
    return answer


def answer_from_documents(question):
    found = search(question)
    if not found:
        return "I don't know. / لا أعرف."
    prompt = "Information:\n" + "\n".join(found) + "\n\nQuestion: " + question
    if re.search(r"[\u0600-\u06ff]", question):
        prompt += "\n\nأجب باللغة العربية فقط."
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    return call_llm(messages)["content"].strip()


def ask(question):
    question, blocked = check(question)
    if blocked:
        return f"Request refused: {blocked}"
    numbers = re.findall(r"\d+", question)
    if len(numbers) >= 3:  # tenure, fee and support calls: this describes a customer
        return answer_with_tool(question)
    return answer_from_documents(question)

if __name__ == "__main__":
    print(ask(sys.argv[1]))