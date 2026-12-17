# Can a fixed evaluation budget rule out hidden capability loss?

**Decision. Stop development of the proposed polynomial interval as a better release test.** It narrows the average interval in the balanced simulations, but all six field comparisons give a tighter upper limit with a simple empirical positive-part baseline. The zero-change controls do not certify the proposed two-point margin. A separate post hoc calculation explains one limitation of the experimental design.

[Protocol frozen before scoring](protocol.md) · [Field and simulation results](results.json) · [Mathematical details](bounds.md)

![Controlled and field comparisons of hidden loss intervals](hidden-loss.png)

## Public outcomes

Hidden loss is the average of the per-task decreases in success probability, with improvements contributing zero. Intervals are pointwise 95% statements for the equally weighted **fixed tasks**, conditional on independent runs with stationary probabilities. They do not include uncertainty about future workload mix or correlated infrastructure failures. All numbers in the table are percentages or percentage points. Every interval below has lower endpoint zero.

| Comparison | Tasks × repeats per arm | Old / new success | Polynomial upper limit | Simple upper limit |
|---|---:|---:|---:|---:|
| SWE, primary | 500 × 4 | 16.35 / 24.95 | 9.87 | 6.64 |
| SWE, reserved | 500 × 4 | 16.60 / 23.40 | 11.80 | 7.64 |
| SWE, unchanged | 500 × 4 | 16.35 / 16.60 | 12.53 | 7.84 |
| Retail, primary | 115 × 2 | 61.74 / 71.74 | 27.83 | 20.06 |
| Retail, reserved | 115 × 2 | 59.13 / 69.57 | 28.28 | 21.36 |
| Retail, unchanged | 115 × 2 | 61.74 / 59.13 | 31.24 | 24.40 |

SWE uses Qwen3-32B at the default temperature with nano-agent as incumbent and R2E-Gym as replacement. Retail compares the released GPT-4o and Sonnet 3.5 configurations, including their simulated user interactions. The unchanged comparison takes disjoint blocks from the incumbent. Reserved repeats use the same tasks and cannot determine the true underlying loss. The portfolio of intervals was evaluated side by side; choosing the smallest endpoint after observing outcomes does not carry a simultaneous 95% guarantee. The larger SWE raw success rate provides no proof of a two-point bound on hidden deterioration.

## Controlled updates

Each of nine conditions used 2,000 simulated benchmarks. The balanced update changed probability from 0.4 to 0.6 on a quarter of tasks and from 0.6 to 0.4 on another quarter. Average accuracy was unchanged and hidden loss was five points. The per-version budget was 2,000, 2,000 and 1,984 rollouts for two, four and eight repeats, respectively.

| Repeats | Polynomial mean upper limit, unchanged | Polynomial mean upper limit, balanced | Positive loss detected, balanced |
|---:|---:|---:|---:|
| 2 | 16.59 | 17.77 | 0 / 2,000 |
| 4 | 12.53 | 14.18 | 0 / 2,000 |
| 8 | 10.32 | 12.70 | 7 / 2,000 |

The polynomial method certified two points in zero unchanged simulations at each design. In the eight-repeat balanced design the empirical positive-part upper limit averaged 14.59 points, versus 12.70 for the polynomial method. For a uniform ten-point decline at four repeats the signed mean detected deterioration in all 2,000 simulations and the polynomial interval in 65.65%. Average change is useful for that easier case. These Monte Carlo proportions describe the specified scenarios.

## A design limit, derived after inspecting the results

Consider an unchanged agent with 50% success on every task. For the fixed two-, four- and eight-repeat designs, **no procedure that gives a valid 95% upper bound for every vector of task probabilities can certify a two-point margin on that unchanged population with probability higher than 22.3%, 30.9% or 41.3%, respectively** (rounded up). The construction compares the unchanged system with an update whose average accuracy is identical and whose hidden loss is just over two points. [Derivation and assumptions](bounds.md) · [Computed limits](power_limit.json)

At a fixed 500 tasks, evaluating the same formula for 1 through 14 repeats puts the ceiling at 77.0% for 13 repeats and 80.4% for 14 (rounded up). Thus an 80% chance to certify this unchanged agent requires at least 14 repeats per task per version under equal allocation, or 14,000 total rollouts across both versions. This necessary condition does not establish that 14 repeats suffice.

These are ceilings on the probability of making a particular release decision. They are not achieved power, bounds for the released datasets, paper acceptance odds, or a budget lower bound for all adaptive designs. A research direction worth separate investigation is how evaluators can trade broader task coverage for more repeated runs or justify assumptions about which tasks can regress. This pilot did not validate such a design.

## Reproduction and data credits

From the repository root, with NumPy, SciPy and Matplotlib installed (tested with 2.5.1, 1.18.0 and 3.11.1 respectively):

```sh
python experiments/hidden_loss/analysis.py
python experiments/hidden_loss/power_limit.py
python experiments/hidden_loss/figure.py
python -m pytest tests/unit/test_hidden_loss_pilot.py
```

To refresh the compact outcome matrix first, run `python experiments/hidden_loss/acquire.py`. All computations use released scores or simulation. [Pinned file URLs, hashes, and outcome counts](sources.json) · [Binary grades by task and trial](grades.json)

The SWE grades are adapted from Bjarni Haukur Bjarnason, André Silva and Martin Monperrus, [On Randomness in Agentic Evals](https://arxiv.org/abs/2602.07150), [ASSERT-KTH release](https://huggingface.co/datasets/ASSERT-KTH/agentic-evals-artifacts) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Resolved instances count as successes; unresolved instances, empty patches and infrastructure errors count as failures. The downloader reconciles the outcome categories against every submitted task in all 20 files. Retail grades are adapted from Sierra Research's [τ-bench historical trajectories](https://github.com/sierra-research/tau-bench/tree/59a200c6d575d595120f1cb70fea53cef0632f6b/historical_trajectories) under its [MIT license](https://github.com/sierra-research/tau-bench/blob/59a200c6d575d595120f1cb70fea53cef0632f6b/LICENSE). The matrix retains all four and eight trials per retail task; the study uses four per agent for equal budgets.
