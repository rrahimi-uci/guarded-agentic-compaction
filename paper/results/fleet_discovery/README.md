# Can pooling production traces find additional automation opportunities?

Across 10,785 later sessions the pooled catalogue matched 95 and an equally budgeted harness-specific frequency miner matched 81. Pooling added 14 matches (0.130 percentage points, paired account-cluster 95% interval 0.055–0.226). All extra matches were on the pooled side, nine on previously unseen accounts. The weekly gains were 2, 1, 1, 1, 2, 2, 3, and 2. Five entries met the registered three-account support floor in each primary catalogue, below the cap of eight. Four of the five pooled patterns appeared in multiple harnesses during discovery and four during evaluation. All 14 extra matches involved two file reads, 12 in OpenCode and two in Kilo. Seven OpenCode pairs supplied a path, offset and limit on both reads. Different paths or offsets receive the same type skeleton; deciding the second call could still require the model. Compatibility of tools carrying the same name across harnesses remains unknown.

| Evaluation unit | Incoming | Eligible read pairs | Seen anywhere in discovery | Pooled | Local, same budget | Local, up to eight per harness |
|---|---:|---:|---:|---:|---:|---:|
| Session opening (registered) | 10,785 | 278 | 142 | 95 | 81 | 81 |
| User-turn opening (exploratory) | 73,630 | 2,208 | 1,781 | 770 | 621 | 934 |

On user turns the pooled and local catalogues each had eight entries under the equal budget. Pooled alone matched 263 turns, local alone 114. Their net coverage difference of 0.202 percentage points has a 95% account-cluster interval of −0.119 to 0.641. Allowing up to eight entries per harness produced 22 entries and 164 more matches than pooling. Candidate slots are a proxy for review effort. Human minutes were unmeasured.

**Request volume.** Across 973,565 later model requests, the two opening decisions on the 95 pooled session matches represent at most 190 requests (0.0195%) under the optimistic assumption that both could be eliminated and the continuation stays identical. The incremental opportunity over the local catalogue is at most 28 opening requests (0.0029%). At user-turn boundaries the analogous pooled figure is 1,540 requests (0.158%). These are arithmetic limits for the measured policy and mechanism. They do not measure savings, downstream model behavior, or the cost of either opening call.

**Population reconciliation.** All 16 pinned weekly shards total 14,036 released session IDs and 1,222,199 requests, including subagents and the benchmark harness. Sessions stop at weekly boundaries in this release. Excluding child sessions reproduces the dataset card's 12,002 sessions and 1,186,582 requests exactly. On later top-level sessions excluding the SWE-bench harness, the frozen lists matched 87 versus 76 of 9,135, an additional 0.120 percentage points (95% interval 0.047–0.213). This sensitivity uses the registered full-population discovery catalogues. It does not retrain on the restricted subset.

**Evidence boundary.** The screen starts from uncurated traffic and compares two frequency miners. Arguments are type skeletons, returned payloads are unavailable, and an observed successful read is a retrospective filter. This release cannot establish runnable data bindings, equal permissions, output quality or lifecycle savings. For the executable study, collect approved replayable reads, task success, tool contracts and usage prices. Give the compiler, a frequency miner plus coding model, and an engineer the same discovery logs, budget, existing optimizations and fallback. Freeze all three policies, then compare net cost per 1,000 incoming tasks on later groups at the same error target, including review, failures, maintenance and fallback. The present data provide no measured compiler advantage over either authoring baseline.

**Reproduction.** Install the project's development environment plus PyArrow, fsspec with HTTP support, and requests. The complete evidence is below this directory. Raw data stay outside the repository. Each command fetches from the pinned revision or reuses its local cache. For an independent retrieval use an empty cache. Replace `/tmp/fleet-output` with an empty output directory. Verify each discovery catalogue against the checked-in file before evaluating.

```sh
python paper/scripts/fleet_discovery.py discovery /tmp/fleet-cache /tmp/fleet-output
python paper/scripts/fleet_discovery.py evaluation /tmp/fleet-cache /tmp/fleet-output --frozen-sha256 4a34b8b021f248b5033ed5cca8d5e44a8408d1903daf89f162a4031de9939c1b
python paper/scripts/fleet_discovery.py discovery /tmp/fleet-cache /tmp/fleet-output/turns --unit turn
python paper/scripts/fleet_discovery.py evaluation /tmp/fleet-cache /tmp/fleet-output/turns --unit turn --frozen-sha256 b087f0e76dfef7aeec3f35130d4dd88a295cdc9ab3460147c1daec97a95b86ac
python paper/scripts/fleet_discovery_population.py /tmp/fleet-cache /tmp/fleet-output
```

Derived aggregate evidence from William Nixon, Muxin Tian, Yunjia Zheng, Haryadi S. Gunawi and Juncheng Yang. *From Requests to Sessions*, 2026. The source trace is licensed under CC BY 4.0. Here the release was filtered, grouped, and summarized by two discovery policies. [Dataset and license](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/8e19f778bea4574b727df4f3b6f3faf598fa3dd4) · [Study](https://doi.org/10.5281/zenodo.23903440)

**Paired execution check on existing public workloads.** Run
`python paper/scripts/fleet_discovery_execution.py paper/results/substitution_development` to regenerate
public-execution.json. On GitHub both sources share the same 80 recorded executions. On PyPI, forcing the compiler cost $0.145 per 1,000 incoming cases versus $0.080 for the trace-informed writer. All 80 task contracts were met by each. The paired exploratory difference was $0.064 per 1,000 (95% interval $0.051–$0.077). Runtime fallback is included. The two compiler discovery modes produced zero admitted artifacts; a deployed refusal would use the default. These development-arm comparisons exclude authoring, calibration, and maintenance. They cannot be extrapolated to the production traces.
