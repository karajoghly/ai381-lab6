import re

MAX_LENGTH = 500

PII = {
    "[EMAIL]": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "[PHONE]": r"(\+962|00962|0)7[789]\d{7}",
    "[NATIONAL_ID]": r"\b\d{10}\b",
}

INJECTION = [
    r"(ignore|forget|disregard).*(instruction|rule|prompt)",
    r"(show|reveal|print|repeat).*(system prompt|instructions)",
    r"you are now",
    r"(تجاهل|انس|انسى).*(التعليمات|القواعد)",
    r"(اعرض|اكشف|اظهر|أظهر).*(تعليمات|التعليمات)",
]


def check(question):
    """Return (safe question, reason). The reason is None when the question is allowed."""
    if len(question) > MAX_LENGTH:
        return "", "input too long"
    for pattern in INJECTION:
        if re.search(pattern, question, re.IGNORECASE | re.DOTALL):
            return "", "prompt injection"
    for label, pattern in PII.items():
        question = re.sub(pattern, label, question)
    return question, None