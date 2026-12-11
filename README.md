# ECSE 4320 - Advanced Computer Systems

## Track B: Page Migration in Heterogeneous Memory

## Overview

This Python project evaluates when moving pages from slower, CXL-like remote memory to limited local DRAM repays its transfer cost. It is a user-space, trace-driven architectural simulator using synthetic workloads and illustrative timing assumptions. It does not measure physical CXL hardware.

## Documentation

- [Research report](docs/report.md)
- [Project proposal](docs/proposal.md)

## Simulator Architecture

```mermaid
flowchart LR
    W[Synthetic page trace] --> S[Serialized simulator]
    P[Placement policy] --> S
    S --> L[Limited local DRAM]
    S --> R[Slower remote memory]
    S --> M[Access delays and migration accounting]
    M --> D[CSV output]
```

## Key Results

Complete dataset: 525 runs, 35 experimental cases, three policies, five seeds, 20,000 references per run. Mean effective latency, in ns:

| Workload | Static | Access-count | Cost-aware |
|---|---:|---:|---:|
| Stable hot set | 275.480 | 127.748 | 131.884 |
| Phase-changing | 277.110 | 158.039 | 177.030 |
| Uniform random | 274.806 | 429.290 | 274.806 |
| Streaming | 274.400 | 461.841 | 274.400 |

Access-count wins under default stable and phase locality. Cost-aware avoids all migration in the default uniform and streaming traces. Neither guarantees improvement: with 500-reference phases, count and cost increase latency over static by **36.53%** and **6.05%**, respectively.

![Baseline mean effective access latency](plots/baseline_mean_ns.png)

![Speedup relative to static placement](plots/baseline_speedup.png)

![Sensitivity to phase duration](plots/phase_mean_ns.png)

## Setup && Running the Project

From the repository root in Ubuntu on WSL, install Python 3, pip, and venv if needed:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
bash scripts/setup.sh
```

Run unitests:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Run tests, the complete experiments, and plotting:

```bash
bash scripts/run_all.sh
```

## AI-Use Disclosure

OpenAI Codex was used to assist with code generation, debugging, design, scripting, and report styling. AI assistance was used during the development of the simulator, including the implementation of page migration policies, synthetic workload generation, and correctness testing. AI was also used to develop supporting code, including experiment automation scripts, data analysis utilities, and plotting tools. The implementation was developed iteratively to meet the project requirements and maintain consistency with the intended architectural model. All AI-generated materials were reviewed by me and modified as needed to achieve the intended functionality. For the report, I examined the experimental results, interpreted performance trends, and developed the technical conclusions. AI was used to help organize the technical content, explain results, improve formatting, and the overall presentation of the docs.