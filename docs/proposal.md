# Project Proposal

**Topic:** Suggested Topic 3: Page Migration in Heterogeneous Memory

## Problem Statement and Motivation

The goal of this project is to figure out when moving memory pages from slower remote memory to faster local memory is actually worth it.

In a heterogeneous memory system, local DRAM is faster but has limited capacity compared to remote CXL memory. Moving frequently accessed pages into local memory can improve performance, but moving those pages also takes time and bandwidth.

I want to investigate whether considering the cost of migration before moving a page can help improve performance and avoid unnecessary page transfers.

## Questions

- When is migrating a memory page worth the cost?
- How do different memory access patterns affect migration performance?
- How does cost-aware migration compare to simpler migration policies?
- When does page migration actually make performance worse?
- How do memory capacity, latency, bandwidth, and page size affect performance?

## Approach and Baseline

I will use Python to build a simulator that models fast local DRAM and slower remote CXL memory.

The project will compare three policies:

- **Static Placement:** Pages remain in their original memory tier throughout the simulation. This will serve as the main baseline.
- **Access-Count Migration:** Pages are moved into local memory after reaching a certain number of remote accesses.
- **Cost-Aware Migration:** Pages are moved when their estimated future latency savings are large enough to justify the migration cost.

Both dynamic policies will use least recently used (LRU) eviction when local memory is full. The cost-aware policy will also use a safety margin and cooldown period to help prevent unnecessary migrations.

All three policies will use the same workloads and initial memory placement to make the comparisons fair.

## Expected Contribution

The main goal is to better understand the tradeoff between the performance benefits of page migration and its associated costs.

I expect migration to help when pages are frequently reused, but it may hurt performance when memory accesses are random or change too quickly. I also want to see whether the cost-aware policy can avoid unnecessary migrations compared to the simpler access-count policy.

## Scope and Assumptions

The simulator will use the following default configuration:

| Parameter | Default Value |
|---|---:|
| Total memory pages | 4,096 |
| Local memory capacity | 512 pages |
| Page size | 4 KiB |
| Local memory latency | 100 ns |
| Remote memory latency | 300 ns |
| Migration bandwidth | 10 GB/s |
| Fixed overhead per transfer | 100 ns |

These values are simulation assumptions, not measurements from actual hardware.

To keep the project manageable, memory accesses and page transfers will occur one at a time. The simulator will not model CPU execution, caches, parallel memory accesses, or actual CXL hardware.

## Methodology and Experiments

Four synthetic workloads will be used:

- **Stable hot set:** The same group of pages is frequently accessed.
- **Phase-changing:** The frequently accessed pages change over time.
- **Uniform random:** Pages are accessed randomly.
- **Streaming:** Pages are accessed sequentially in a repeating pattern.

Each workload will be tested using all three policies, with five repetitions and 20,000 memory accesses per run. The streaming workload is deterministic, while the other workloads use different random seeds.

The experiments will also investigate how performance changes when varying:

- Local memory capacity.
- Remote memory latency.
- Migration bandwidth.
- Page size.
- Workload phase duration.
- Migration policy settings.

I will use unit tests and small hand-calculated examples to check the simulator's correctness. Experimental results will be saved in CSV files and used to generate comparison plots.

## Evaluation

The policies will be compared using the following metrics:

- Total simulated execution time.
- Average, median, p95, and p99 access latency.
- Memory accesses per second.
- Percentage of local and remote accesses.
- Number of page promotions and evictions.
- Migration traffic and overhead.
- Speedup compared to static placement.

## Risks and Limitations

The main limitation is that this is a simplified simulator rather than an actual hardware implementation. Synthetic workloads may not accurately represent real applications, and previous access patterns may not always predict future accesses.

There is also a possibility that the cost-aware policy will perform worse than the simpler access-count policy in certain situations. These results will still be useful for understanding the advantages and disadvantages of each approach.

Unit tests, different workload types, and parameter sensitivity experiments will be used to help address these limitations.