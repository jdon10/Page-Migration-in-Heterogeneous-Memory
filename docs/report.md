# Performance Evaluation of Cost-Aware Page Migration Policies in Heterogeneous DRAM-CXL Memory Systems

## Abstract

This project investigates when moving memory pages from slower remote memory to faster local memory is worth the migration cost. A Python simulator was used to compare static placement, access-count migration, and cost-aware migration across four synthetic workloads.

A total of 525 simulation runs were performed using different memory configurations and policy settings. Both migration policies improved performance when pages were frequently reused. However, access-count migration performed poorly under random and streaming workloads, while cost-aware migration avoided unnecessary page transfers.

The results show that the effectiveness of page migration depends on memory access patterns, migration costs, and how quickly the policies adapt. All results are simulated rather than measured on physical CXL hardware.

## Introduction and Related Work

Local DRAM provides fast access to data, but its capacity is limited. Compute Express Link (CXL) provides a way for processors to access additional device-attached memory [1]. In a system with multiple memory tiers, frequently accessed (hot) pages can be placed in faster memory, while less frequently accessed (cold) pages can stay in slower memory.

The issue is that moving a page takes time and bandwidth. If local memory is full, another page also needs to be moved out. A page that was popular earlier may not be popular by the time it is moved. The main question I wanted to investigate was whether taking migration cost into account helps avoid unnecessary page movement.

Several existing research projects address similar problems. TPP (Transparent Page Placement) uses operating-system mechanisms to move hot and cold pages between memory tiers in CXL-enabled systems [2]. Thermostat explores hot/cold page classification and the effects of page granularity in two-tier memory [3]. Nimble looks at reducing the overhead of page migration through techniques such as parallel copying and concurrent migration [4]. AutoTiering studies page management decisions that consider both access locality and memory tier [5].

These systems are more complex than the simulator used in this project. Rather than trying to recreate a full operating-system memory manager, this project focuses on comparing three simple policies and understanding how page reuse and transfer costs affect their performance.

## Simulator Design and Migration Policies

The simulator is implemented in [`src/simulator.py`](../src/simulator.py). It represents memory pages as integer IDs. The first set of pages starts in local memory, and the rest start in remote memory. Local memory uses an ordered dictionary to track which pages were accessed most recently.

| Parameter | Default value |
|---|---:|
| Total pages | 4,096 |
| Local memory capacity | 512 pages |
| Page size | 4 KiB |
| Local access latency | 100 ns |
| Remote access latency | 300 ns |
| Migration bandwidth | 10 GB/s |
| Fixed overhead per transfer | 100 ns |
| Access-count threshold | 4 accesses |
| Cost-aware history window | 1,000 accesses |
| Safety margin | 1.2 |
| Cooldown | 1,000 accesses |

The default parameters are defined in the simulator's configuration class and in `configs/default.json`.

Each page access is charged either the local or remote latency. When a remote access triggers migration, the simulator also charges the cost of promoting that page and evicting a local page. The triggering access still counts as remote; only later accesses benefit from the new placement.

### Migration policies

**Static placement:** Pages remain in their initial memory tier throughout the run. This is the main baseline because it has no migration overhead.

**Access-count migration (`count`):** A counter tracks remote accesses to each page. When the counter reaches a threshold, the page is promoted to local memory. If local memory is full, the least recently used (LRU) local page is moved back to remote memory. Counters are reset when pages are promoted or evicted, but otherwise do not decay. This means even accesses that are spread far apart can eventually trigger a migration.

**Cost-aware migration (`cost`):** The simulator counts how often a page appeared in the most recent 1,000 references, including the current reference. It uses that count as an estimate of future reuse and only promotes the page when the estimated latency savings exceed the migration cost multiplied by the safety margin. A cooldown helps prevent recently evicted pages from being immediately moved back into local memory.. This policy uses the same LRU eviction strategy as the count policy.

The cost-aware policy does not know future accesses. It uses recent history as an estimate, and it accounts for the transfer cost of an eviction but not the future local hits lost by evicting that page.

### Migration cost and break-even point

The time required to transfer one page is calculated as:

`Transfer cost = fixed overhead + page size / bandwidth`

Using the default values, 10 GB/s is equivalent to 10 bytes/ns:

`Transfer cost = 100 + 4096 / 10 = 509.6 ns`

Since local memory starts full, each promotion also requires an eviction. The total migration cost is therefore 1,019.2 ns. Each later access served locally instead of remotely saves 300 − 100 = 200 ns.

`Break-even accesses = migration cost / savings per access`

`Break-even accesses = 1019.2 / 200 = 5.096`

This means at least six subsequent local accesses are needed to recover the transfer cost and obtain a positive benefit, assuming the page stays local and ignoring the value lost by evicting another page. Five accesses save only 1,000 ns, while six save 1,200 ns. If local and remote latency are equal, copying cannot be repaid through latency savings.

The cost-aware policy uses a stricter condition:

`Recent accesses × (remote latency − local latency) > safety margin × migration cost`

With a safety margin of 1.2, the required savings exceed 1,223.04 ns, so at least seven recent accesses are required, assuming the cooldown has expired. This is a prediction based on previous accesses, not a guarantee that the page will be reused seven more times.

## Experimental Methodology and Validation

The project uses Python, NumPy, pandas, and Matplotlib. It can run in Ubuntu on WSL without actual CXL hardware. All memory accesses and transfers are modeled as happening one at a time, so simulated time is separate from the actual runtime of the Python program.

The workload generator in [`src/workloads.py`](../src/workloads.py) creates four types of traces:

- **Stable hot set:** The same group of 128 pages receives most of the accesses.
- **Phase-changing:** A new random hot set is selected at the end of each phase. The default phase lasts 5,000 references.
- **Uniform random:** Pages are selected randomly from the entire page space.
- **Streaming:** Pages are accessed sequentially in a repeating cycle.

For the first two workloads, 90% of references are selected from the hot set and the remaining 10% from the full page space (which can also include hot pages). Synthetic traces make it easier to control locality, although they do not represent actual application traces.

Each policy receives the same trace and initial placement for a given experiment and seed. The complete dataset contains 525 runs (35 cases × three policies × five repetitions), each with 20,000 references. Seeds 11-15 are used; streaming is deterministic, so its repetitions are identical. Each parameter was tested individually while keeping the
remaining parameters at their default values.

| Experiment | Values tested |
|---|---|
| Baseline | All four workloads |
| Local capacity | 205, 410, 512, 1,024, 2,048 pages |
| Remote latency | 150, 200, 300, 500, 1,000 ns |
| Migration bandwidth | 1, 5, 10, 20, 40 GB/s |
| Page size | 4 KiB, 16 KiB, 64 KiB, 2 MiB |
| Phase duration | 500, 2,000, 5,000, 10,000 references |
| Count threshold | 2, 4, 8, 16 |
| Safety margin | 1, 1.2, 2, 4 |

The parameter sweeps use stable locality except for the phase-duration sweep, which uses the phase-changing workload. The same seeds are used across the sweeps; no separate tuning and evaluation datasets were used.

The main metrics are total simulated time, mean and median access latency, p95 and p99 latency, modeled accesses per second, local/remote access fractions, promotions and evictions, migration traffic and overhead, and speedup relative to static placement. Migration delays are included in the access that triggers them. Speedups are calculated against the matching static run and then averaged. Error bars show sample standard deviations across repetitions, not confidence intervals. Reported tail latencies are averages of per-run percentiles.

### Correctness checks

The seven unit tests cover a hand-calculated trace, static placement, equal local and remote latency, reproducibility, causality, invalid configurations, and accounting invariants. All seven unit tests passed successfully.

For example, the hand-calculated test uses the trace `[1, 1, 0]` with one local slot initially holding page 0. A 100-byte page transfer costs 10 ns with no fixed overhead. With a count threshold of one, the three references cost 320, 100, and 320 ns, totaling 740 ns. The test also checks two promotions, two evictions, and 400 bytes of migration traffic.

The experimental results were checked by reproducing the simulation runs and comparing the generated data with the original CSV files.

## Results

The results come from [`data/raw/runs.csv`](../data/raw/runs.csv) and [`data/processed/summary.csv`](../data/processed/summary.csv). The plots use `count` for access-count and `cost` for cost-aware migration.

### Baseline performance

| Workload | Static (ns) | Count (ns) | Cost (ns) | Count speedup | Cost speedup |
|---|---:|---:|---:|---:|---:|
| Stable | 275.480 | 127.748 | 131.884 | 2.156× | 2.089× |
| Phase-changing | 277.110 | 158.039 | 177.030 | 1.753× | 1.565× |
| Uniform random | 274.806 | 429.290 | 274.806 | 0.640× | 1.000× |
| Streaming | 274.400 | 461.841 | 274.400 | 0.594× | 1.000× |

![Baseline mean latency](../plots/baseline_mean_ns.png)

Both migration policies work well when the same pages are accessed repeatedly. For stable locality, count reduces average latency by 53.63% and cost by 52.13%. In total simulated time, static, count, and cost take about 5.510, 2.555, and 2.638 ms, respectively. Count is slightly faster because it promotes useful pages sooner. The difference becomes larger when the hot set changes, since cost waits for more evidence before migrating.

The opposite happens with random and streaming workloads. Count increases average latency by 56.22% and 68.31%, respectively. Cost makes no migrations in either case and matches static placement. This shows why moving a page just because it has reached an access threshold is not always a good idea.

### Local accesses and migration overhead

| Workload | Count local hits (%) | Cost local hits (%) | Count promotions | Cost promotions | Count traffic (MiB) | Cost traffic (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| Stable | 89.143 | 86.922 | 118.4 | 112.4 | 0.925 | 0.878 |
| Phase-changing | 82.686 | 73.007 | 459.4 | 452.2 | 3.589 | 3.533 |
| Uniform random | 12.539 | 12.597 | 3,029.2 | 0 | 23.666 | 0 |
| Streaming | 10.400 | 12.800 | 3,584.0 | 0 | 28.000 | 0 |

Each promotion also has one eviction. Fractional counts are averages across runs. Remote access fractions are 100% minus the local fractions. Static local fractions are 12.260%, 11.445%, 12.597%, and 12.800% for the four workloads, respectively, and static has no migration traffic.

![Migration traffic](../plots/baseline_traffic_bytes.png)

The count policy spends about 36% of its simulated time migrating pages under random accesses and 40% under streaming accesses. The copying provides little or no extra locality. In the streaming workload, a page is not reused until 4,096 references later, which is longer than the cost-aware history window. Cost therefore avoids these transfers. Count accumulates accesses over multiple passes even though the pages are unlikely to remain local until their next use.

### Tail latency

![p99 effective access latency](../plots/baseline_p99_ns.png)

A normal remote access costs 300 ns. If it triggers both a promotion and an eviction, it costs 1,319.2 ns. For phase-changing workloads, both dynamic policies increase p99 latency from 300 ns to 1,319.2 ns even though their average latency improves. The count policy also has p95 and p99 values of 1,319.2 ns for random and streaming workloads. Most of the other workloads maintained p95 and p99 latencies of 300 ns. This shows that migration overhead can affect individual accesses even when average performance improves. This shows why looking only at average latency can hide expensive individual accesses.

### Local memory capacity

![Capacity sensitivity](../plots/capacity_mean_ns.png)

Increasing local capacity from 205 to 2,048 pages reduces static latency from 290.768 to 207.774 ns. Count improves from 130.216 to 116.307 ns, and cost from 134.691 to 119.023 ns. Having more local space makes it easier to keep useful pages and reduces the need for transfers. However, even the smallest tested capacity can fit the 128-page hot set, so this experiment does not show what happens when the hot set is larger than local memory.

### Remote memory latency and migration bandwidth

![Remote latency sensitivity](../plots/latency_mean_ns.png)

When remote latency is only 150 ns, cost makes no migrations and matches static at 143.870 ns. Count reaches 111.462 ns because the stable hot pages are reused long enough to repay copying. At 1,000 ns remote latency, cost reaches 195.969 ns compared to count's 203.747 ns. A larger difference between local and remote latency makes migration easier to justify.

![Migration bandwidth sensitivity](../plots/bandwidth_mean_ns.png)

At 1 GB/s, a promotion and eviction cost 8,392 ns. Cost rejects all migrations, while count still improves stable-workload latency to 171.395 ns compared with static's 275.480 ns. At 40 GB/s, cost and count reach 122.917 and 124.110 ns, respectively. Faster copying makes the cost-aware policy less restrictive. The count policy's decisions do not depend on bandwidth, even though its copying costs change.

### Page size

![Page size sensitivity](../plots/page_size_mean_ns.png)

Larger pages take longer to copy. With 2 MiB pages, count is about 9.46 times slower than static, and migration accounts for about 95% of simulated time despite a high local hit rate. Cost avoids migration completely at 64 KiB and 2 MiB. One interesting detail is that count's p99 still stays at 300 ns in the large-page runs because fewer than 1% of accesses trigger migrations.

The number of pages remains fixed during this experiment, so the total memory size in bytes also increases with page size. This is not a fixed-size application experiment and does not model any address-translation benefits of larger pages.

### Workload phase duration

![Phase duration sensitivity](../plots/phase_mean_ns.png)

With 500-reference phases, count increases latency by 36.53% and cost by 6.05%. The hot set changes before either policy can consistently recover its migration costs. Cost's 1,000-reference history can also include accesses from previous phases. With longer phases, both policies have more time to benefit from the pages they moved. This is a case where even cost-aware migration is worse than doing nothing.

### Migration policy settings

| Count threshold | Mean latency (ns) | Safety margin | Mean latency (ns) |
|---:|---:|---:|---:|
| 2 | 140.830 | 1.0 | 130.136 |
| 4 | 127.748 | 1.2 | 131.884 |
| 8 | 131.920 | 2.0 | 153.990 |
| 16 | 140.864 | 4.0 | 275.246 |

A threshold of two causes more migrations than necessary, while a threshold of sixteen delays useful migrations. Four performs best among the tested settings for the stable workload. Increasing the cost-aware safety margin also makes the policy slower to promote useful pages. At a margin of four, it barely migrates at all. These settings are not necessarily optimal for other workloads because the experiments reuse the same seeds.

Overall, the cost-aware policy prevents some expensive transfers, but it can also be too conservative. The break-even calculation explains how much reuse is needed to repay copying, while the experiments show that predicting that reuse is the difficult part.

## Limitations and next steps

The biggest limitation is that this is a simplified simulator. It does not model physical CXL devices, CPU execution, caches, memory-level parallelism, asynchronous transfers, or bandwidth contention. Every eviction is charged a full page transfer, and the cost of maintaining policy metadata is not included in the timing model.

The synthetic workloads provide controlled comparisons, but they do not represent all real applications. All tested hot sets fit in local memory, page-size sweeps change the total byte footprint, and the experiments use a limited set of seeds. The cost-aware policy also does not estimate the future usefulness of the local page it evicts. These limitations mean that the numerical results should be interpreted within the simulator rather than as predictions of actual CXL performance.

For future work, I would like to test real application traces, larger hot sets, and additional independent seeds. It would also be useful to model overlapping memory accesses and migration, measure transfer costs on actual hardware, and improve the cost-aware policy by considering the value of the page being evicted.

## Conclusion

This project showed that page migration can improve memory performance when pages are accessed frequently enough to recover the cost of moving them. Access-count migration performed better under stable and phase-changing workloads because it moved useful pages into local memory sooner. However, it also caused unnecessary migration under random and streaming workloads. The cost-aware policy avoided many unnecessary transfers, although it sometimes missed opportunities to improve performance. Overall, neither policy performed the best in every situation. The effectiveness of page migration depends on workload locality, memory configuration, and migration overhead.

## References

1. Ahmad Danesh. "The Benefits of Serial-Attached Memory with Compute Express Link." CXL Consortium, 2020. [Article](https://computeexpresslink.org/blog/the-benefits-of-serial-attached-memory-with-compute-express-link-2349/).

2. Hasan Al Maruf et al. "TPP: Transparent Page Placement for CXL-Enabled Tiered-Memory." ASPLOS, 2023. [DOI: 10.1145/3582016.3582063](https://doi.org/10.1145/3582016.3582063).

3. Neha Agarwal and Thomas F. Wenisch. "Thermostat: Application-transparent Page Management for Two-tiered Main Memory." ASPLOS, 2017. [DOI: 10.1145/3037697.3037706](https://doi.org/10.1145/3037697.3037706).

4. Zi Yan, Daniel Lustig, David Nellans, and Abhishek Bhattacharjee. "Nimble Page Management for Tiered Memory Systems." ASPLOS, 2019. [DOI: 10.1145/3297858.3304024](https://doi.org/10.1145/3297858.3304024).

5. Jonghyeon Kim, Wonkyo Choe, and Jeongseob Ahn. "Exploring the Design Space of Page Management for Multi-Tiered Memory Systems." USENIX ATC, 2021. [Paper](https://www.usenix.org/conference/atc21/presentation/kim-jonghyeon).