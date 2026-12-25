# Cost

## Benchmark

| Where | Concurrency | First token (s) | Tokens/s | USD per 1M output tokens |
|---|---:|---:|---:|---:|
| GitHub Codespace (4 cores) | 1 | 1.34 | 6.81 | not billed per token |
| GitHub Codespace (4 cores) | 4 | 3.86 | 9.97 | not billed per token |
| Azure Container Apps (2 vCPU, 4 GiB) | 1 and 4 | not measured | not measured | not measured |

I could not deploy to Azure: my Azure for Students subscription cannot be renewed.

## Estimate for Azure (not a measurement)

Price: 2 vCPU x 0.000024 + 4 GiB x 0.000003 = 0.00006 USD per second (0.216 USD per hour).

Cost per 1M tokens = price per second / tokens per second x 1,000,000

If Azure had the same speed as the Codespace:

- concurrency 1: 0.00006 / 6.81 x 1,000,000 = 8.81 USD
- concurrency 4: 0.00006 / 9.97 x 1,000,000 = 6.02 USD

Azure has 2 vCPUs and the Codespace has 4 cores, so the real cost would probably be higher.

## What I learned

- We pay for time, not for tokens. More tokens per second means cheaper tokens.
- Four requests together make tokens cheaper, but each user waits longer.
- Scale to zero costs nothing when nobody uses the service, but the first user waits.