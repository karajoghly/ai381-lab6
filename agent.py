import json
import os
import re
import sys

import httpx
import mlflow

from guardrails import check
from retriever import search

LLM_URL = "http://localhost:8001/v1/chat/completions"
PREDICT_URL = "http://localhost:8000/predict"
MODEL = "Qwen/Qwen3-0.6B"

mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5001"))
mlflow.set_experiment("lab6-agent")
search = mlflow.trace(search, name="retrieval", span_type="RETRIEVER")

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


@mlflow.trace(name="llm", span_type="CHAT_MODEL")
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
    data = response.json()
    tokens = {
        "input_tokens": data["usage"]["prompt_tokens"],
        "output_tokens": data["usage"]["completion_tokens"],
        "total_tokens": data["usage"]["total_tokens"],
    }
    mlflow.get_current_active_span().set_attribute("mlflow.chat.tokenUsage", tokens)
    return data["choices"][0]["message"]


@mlflow.trace(name="predict_churn", span_type="TOOL")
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


@mlflow.trace(name="agent", span_type="AGENT")
def run_agent(question):
    numbers = re.findall(r"\d+", question)
    if len(numbers) >= 3:  # tenure, fee and support calls: this describes a customer
        return answer_with_tool(question)
    return answer_from_documents(question)


def ask(question):
    question, blocked = check(question)  # before the trace, so it never stores personal data
    if blocked:
        return f"Request refused: {blocked}"
    return run_agent(question)


if __name__ == "__main__":
    print(ask(sys.argv[1]))