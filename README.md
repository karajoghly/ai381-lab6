# AI381 Lab 6: LLM server and RAG agent

An internet company assistant in Arabic and English. It answers from documents, and it
calls my churn model from Labs 2 and 3 as a tool.

The churn API is in [ai381-churn-api](https://github.com/karajoghly/ai381-churn-api).

## How it works

```
question -> guardrails -> describes a customer? -> yes: LLM -> /predict -> LLM -> answer
                                                -> no:  search kb/ -> LLM -> answer
```

| File | What it does |
|---|---|
| `docker-compose.yml` | vLLM (Qwen3-0.6B), churn API, Prometheus, Grafana |
| `retriever.py`, `kb/` | Finds the right document section (TF-IDF) |
| `agent.py` | The agent, with MLflow tracing |
| `guardrails.py` | Length limit, personal data filter, prompt injection |
| `golden.json`, `evaluate.py` | 20 test questions (8 in Arabic), exact match and LLM judge |
| `.github/workflows/eval.yml` | CI gate: red when the quality is below the limit |
| `benchmark.py`, `COST.md` | Speed and cost |

## Run it

```bash
pip install -r requirements.txt
docker compose up -d
mlflow server --port 5001 --backend-store-uri sqlite:///mlflow.db
python agent.py "How long is the router warranty?"
python evaluate.py
```

## Limits

- Not deployed to Azure: my Azure for Students subscription cannot be renewed.
- The benchmark ran on a GitHub Codespace, not on a laptop.
- The search compares letters, not meaning, so it can miss a question with different words.

## AI use

I made a first version of this lab with the help of Claude. I then built this version step
by step with Claude, which gave me explanations, code and debugging help. I ran and tested
everything myself.