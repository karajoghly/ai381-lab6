import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

URL = "http://localhost:8001/v1/chat/completions"
MODEL = "Qwen/Qwen3-0.6B"
REQUESTS = 8


def one_request(i):
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": f"({i}) Why do customers leave? /no_think"}],
        "max_tokens": 64,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    start = time.perf_counter()
    first = None
    tokens = 0
    with httpx.stream("POST", URL, json=body, timeout=300) as response:
        for line in response.iter_lines():
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            event = json.loads(line[6:])
            if first is None and event["choices"] and event["choices"][0]["delta"].get("content"):
                first = time.perf_counter()
            if event.get("usage"):
                tokens = event["usage"]["completion_tokens"]
    return first - start, tokens


def run(concurrency):
    start = time.perf_counter()
    with ThreadPoolExecutor(concurrency) as pool:
        results = list(pool.map(one_request, range(REQUESTS)))
    wall = time.perf_counter() - start
    ttft = statistics.median(r[0] for r in results)
    total_tokens = sum(r[1] for r in results)
    speed = total_tokens / wall
    print(f"concurrency={concurrency}  TTFT={ttft:.2f}s  tokens/s={speed:.2f}")


one_request(0)
run(1)
run(4)