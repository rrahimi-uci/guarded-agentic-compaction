# Randomized receipt delivery and temporal status admission

From the repository root, using the study environment (Python, NumPy, SciPy, provider SDKs, and the installed project), reconstruct the summary offline.

```sh
PYTHONPATH=.:paper/scripts python paper/scripts/prospective_substitution_analysis.py paper/results/prospective_substitution > /tmp/substitution-summary.json
diff -u paper/results/prospective_substitution/summary.json /tmp/substitution-summary.json
```

The three receipt collections contain one row per registered group. Each row lists the serial arm order, whether a prefix was delivered, case digest, observed contract outcome, episode status, repeated-call indicator, priced input and output tokens, request count and elapsed time. Costs use the pinned project price card. Unavailable records remain in the primary denominator. Cost ratios use only pairs completed by both arms. The per-episode latency measures include network and provider latency. A failed request may have unobserved charges.

The status selection digest applies to the decompressed inventory. It includes the embargoed groups. The compressed histories contain the exact time-stamped close/reopen events, merge date and filtered pagination details for each analyzed PR. Author identifiers are hashes. The analysis checks arm assignments and re-derives each status observation from its timeline. It compares the confidence-bounded policy to five controls on the same later queries and resamples each PR as a whole. Calendar-week resampling groups records by creation week. The frozen decision file is derived from calibration alone. The protocol documents the filtered event-count correction made before inspecting held-out outcomes.

The three receipt selections and the status freeze precede their respective analyses. These results are scoped to public snapshots, two APIs and a specified polling schedule. The supplementary protocol describes the source selection, development exclusions, risk budget, end points, fixed comparisons and inference.

The two status tables in the manuscript appendix can also be regenerated.

```sh
PYTHONPATH=.:paper/scripts python paper/scripts/render_prospective_policy.py paper/results/prospective_substitution > /tmp/status-tables.tex
diff -u paper/results/prospective_substitution/policy-tables.tex /tmp/status-tables.tex
```

## Observed results

On 150 GitHub authors, GPT repeated a supplied read with text on 64 records and with native results on zero. The paired reduction was 42.7 percentage points (95% bootstrap interval 34.7–50.7). Each arm met 148 contracts. On PyPI neither carrier triggered a repeat across 150 groups, of which 128 received the prefix. Claude repeated four reads versus zero on 96 independent GitHub authors (exact paired p = 0.125). The price-card estimate for observed token usage across all three runs was $1.81.

The registered status policy admitted three of six cells. It avoided 1,009 of 2,300 later reads, with 17 incorrect statuses. The seven-day rule avoided 1,304 reads with 27 errors. Always reusing yielded 108 errors (4.70% overall) but 59 of 458 (12.88%) on one-day-old scikit-learn PRs. The result supports a cell-specific risk objective. All three admitted cells had later observed risk below 5%. The later sample alone would certify only two of them under the same simultaneous test. The cheaper rules and the confidence-bounded rule trade additional saved reads for errors; no universal economic winner follows from these counts.
