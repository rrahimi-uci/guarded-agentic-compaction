# Substitution development pilot

**Decision.** Keep the positive cost evidence and the compiler refusals. These workloads do not justify the proposed 12,000-episode confirmation study as a route to 9/10. On GitHub, the competing programs produced identical evidence on all 80 comparison cases. On PyPI, the cheaper specification-written program solved the dependent read. Giving its writer traces reduced operating cost further. Every candidate met every contract on these 80 cases in each domain, including clean fallbacks. A cost-only rule therefore makes the same choice as a risk-aware rule on the observed development outcomes. The quality test has yet to change a consequential decision on a later population.

## Observed results

The reference is a parallel-capable agent run again in randomized order among candidate arms within each development group. The candidate prefixes pass native function-call results to the same model. Each cost ratio compares summed estimated model charges on 80 complete pairs. Quality includes every comparison group. The intervals are exploratory paired percentile bootstraps over groups, with 10,000 draws. They omit setup, human time, provider price uncertainty and dependence across upstream owners.

| Domain and candidate | Contracts met, candidate / reference | Estimated provider cost saving | 95% interval |
|---|---:|---:|---:|
| GitHub, specification-written, trace-informed writer and forced compiled prefix | 80 / 80 | 38.43% | 36.3–40.3% |
| PyPI, specification-written | 80 / 79 | 53.82% | 49.5–57.6% |
| PyPI, writer given the discovery traces | 80 / 79 | 59.48% | 55.3–63.0% |
| PyPI, forced compiled prefix | 80 / 79 | 26.97% | 20.8–33.1% |

The GitHub row represents **one execution per case**. The two writers emitted the same program, and direct execution of the compiler proposal produced byte-equivalent observations for the continuation on those 80 cases. The PyPI specification writer selected the source file from the release and read its provenance. Its extra index read was redundant. The writer given 40 development traces omitted that read. Both writers returned to the ordinary agent on nine cases without a unique source file. The compiler’s proposed program read the release and index. It left the filename and provenance decision to the agent. A forced prefix is a diagnostic execution of a synthesized program whose replay gate retired it. None of these rows grants deployment admission.

**Runner sensitivity.** The initial harness passed tool observations as user-message text. On GitHub the model repeated all three reads on 42/80 cases and that arm cost 18.20% more than the initial parallel agent. With native tool responses, it repeated zero reads. Both comparisons and their respective reference runs are retained. The native control was designed after the first run, and also interleaves arm order. The cost estimates depend on the harness. A causal estimate of the message-format effect would require randomizing both formats within the same blocks.

**Reuse economics.** On PyPI the two writers cost an estimated $0.018055 (specification) and $0.072005 (with traces). The trace-informed program subsequently saved an additional $0.00001120 per incoming development case. At these means it takes about **4,817 uses** to recover the additional writer call alone. Charging trace collection, calibration, maintenance and human time would change that threshold. We have no measured deployment volume. Across both domains the pilot recorded **1,278 model-agent episodes**, **2,619 agent requests**, and **four writer requests**, for **$0.38378** at the repository's pinned token prices. Two project/run slots had no episode because the registry project was missing. These are ledger estimates, not invoice amounts. The local archive records the initial rejected configuration. That request and its diagnostic retry returned no usage information. Wall-clock latency per episode was not recorded for these runs.

## Sampling and compiler checks

- GitHub metadata yielded 1,270 distinct authors before the cutoff. We chose one PR per account and used the earliest 120 selected groups for development. The 1,150 remaining inventory entries were left unopened by the pilot. The 119/120 sequential and 120/120 parallel successes use the public PR workflow's grader. This experiment adapts its immutable snapshot tools to a new Responses API runner; the original paper's 58.64% comparison concerns a different cohort and runner.
- PyPI development sampled 120 project names by SHA-256 rank from Simple Index serial 44,535,337. Eleven had no source distribution, 84 had a source file without a publisher, 24 had a publisher and one project was unavailable. A separate check compared index filenames with release types and compared provenance links with the captured Integrity status. All 119 available cases agreed. The 80 comparison groups follow the first 40 discovery groups. These are projects in a researcher-defined task; shared ownership and real deployment frequency remain unverified. [PyPI Integrity API](https://docs.pypi.org/api/integrity/)
- The shipped GRC compiler used the actual turn boundaries and a 40/20/60 development split. All GitHub parallel traces batched the independent reads and gave too few model boundaries for mining. Sequential discovery synthesized the expected three reads. On PyPI both discovery modes synthesized the same two-read opening on the 80 comparison cases. The attempted three-tool family did not yield a compiled filename-to-provenance binding. The replay gates retired the proposals. Sixty diagnostic calibration groups cannot satisfy the 92-clean-group grid threshold even at full coverage, so these retirements alone say little about risk at confirmatory sample size.
- The external OpenHands screen read the checksum-pinned public dataset without executing upstream commands. An initial three-editor-view screen found 1,368 task IDs in development repositories and 493 in reserved repositories. This screen is broader than the paper’s 752-task grounded family. On the 40/20/60 development groups, two mined candidates reached synthesis and neither produced a loop predicate. The reserved repositories consequently supplied no candidate-replay or deployment-effectiveness result. [OpenHands dataset](https://huggingface.co/datasets/nebius/SWE-rebench-openhands-trajectories)

## Reproduction

From the repository root, install the paper's development/live dependencies. Run the first command to recompute every comparison from retained per-case evidence. Its input contains quality, costs, token counts and explicit execution aliases. No provider credentials are needed for this command.

```sh
python paper/scripts/substitution_pilot_report.py paper/results/substitution_development
python -m pytest -q -o addopts='' paper/scripts/test_substitution_development.py tests/unit/test_build_anonymous_archive.py
```

The study drivers below reproduce the procedure on a fresh snapshot or on the archived case and selection files in a **new** run directory. Live acquisition today can return different data. Use the project’s Python environment and a local provider environment file for paid runs.

```sh
python paper/scripts/pypi_provenance_pilot.py "$RUN_DIR/pypi"
python paper/scripts/substitution_github_pilot.py "$RUN_DIR/github"
for domain in github pypi; do
  for source in parallel sequential; do
    python paper/scripts/substitution_pilot_agent.py "$domain" "$RUN_DIR/$domain" --arm "$source" --env-file "$PROVIDER_ENV"
    python paper/scripts/substitution_pilot_compile.py "$domain" "$RUN_DIR/$domain" --source "$source"
  done
  python paper/scripts/substitution_pilot_program.py "$domain" "$RUN_DIR/$domain" spec --execute --env-file "$PROVIDER_ENV"
  python paper/scripts/substitution_pilot_program.py "$domain" "$RUN_DIR/$domain" matched --env-file "$PROVIDER_ENV"
done
python paper/scripts/substitution_pilot_program.py pypi "$RUN_DIR/pypi" matched --execute --env-file "$PROVIDER_ENV"
python paper/scripts/substitution_pilot_forced.py pypi "$RUN_DIR/pypi" --env-file "$PROVIDER_ENV"
for domain in github pypi; do
  python paper/scripts/substitution_pilot_controls.py "$domain" "$RUN_DIR/$domain" --env-file "$PROVIDER_ENV"
done
python paper/scripts/substitution_pilot_grader.py "$RUN_DIR/pypi" "$RUN_DIR/grader.json"
python paper/scripts/substitution_external_pilot.py "$OPENHANDS_PARQUET" "$RUN_DIR/openhands.json"
python paper/scripts/substitution_retained_analysis.py "$MANUSCRIPT/paper/results" > "$RUN_DIR/retained.json"
python paper/scripts/substitution_pilot_report.py "$EVIDENCE_DIR" --from-runs "$RUN_DIR"
```

The public evidence files omit raw PR comments and model transcripts. A separate local audit packet retains the frozen inputs, full turns, programs, per-group outcomes and manuscript review changes. Full table regeneration of the historical studies requires their retained results checkout. The ICML supplement builder runs with `--venue icml --source-root "$MANUSCRIPT"`.
