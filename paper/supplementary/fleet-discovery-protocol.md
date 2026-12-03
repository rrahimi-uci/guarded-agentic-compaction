# Temporal transfer of agent tool openings across a production fleet

## Question and scope

Can pooling earlier sessions identify recurring two-step read openings on later traffic that an equally sized harness-specific catalogue misses? The input is the Harvard MADS FreeInference Agentic Trace (CC BY 4.0), release revision `8e19f778bea4574b727df4f3b6f3faf598fa3dd4`. Use all 16 consecutive weekly partitions. First eight weeks discover, last eight evaluate. A first-week schema inspection preceded registration. Publish the selected catalogues before opening any evaluation partition. No production tool will be invoked.

## Cohort and unit

Use the release's sessions, including empty-tool and subagent sessions. Retain the earliest weekly occurrence of a session identifier. Record repeated identifiers and omit the later copies. A match requires the first two model requests (ordered by released step, starting at zero), with exactly one tool call each. The second request must be tool-triggered, within the same session, and must follow the first. Both tool calls must have category Read, a visible name other than other, an argument skeleton, and an observed ok outcome. Use ordered pairs of (tool name, argument skeleton). Canonicalize JSON object keys. Multiple calls inside a single model request and user-initiated second turns are ineligible. An ok outcome is visible only retrospectively. This is an opportunity screen, not a runtime dispatch rule. Count all sessions in coverage. Do not infer authorization, equality of actual arguments, return values, prices, or avoided calls from a match.

## Comparisons

During discovery a candidate needs three distinct account IDs under its discovery scope. The primary catalogue contains up to eight pooled signatures ranked by count of supporting sessions, breaking ties lexically on the canonical signature. The equal-budget baseline selects up to eight (harness, signature) entries ranked by the same rule and count within harness. A stronger baseline may select eight entries per harness. Also compare the observed union of all earlier eligible signatures, ignoring support and budget, as a recurrence ceiling. Freeze all lists. Do not retune after evaluation. Report how many selected entries actually occur in multiple earlier and later harnesses, which policies match exclusively, and contributions by harness and week.

## Estimation and interpretation

The primary contrast is pooled minus equal-budget local coverage per incoming later session. Report paired discordance counts, a 95% paired account-cluster percentile interval (10,000 draws, seed 20261203), and sensitivity by evaluation week, unseen versus previously observed accounts, and against the larger local budget. An empty eligible set or a zero result is reportable. Package aggregate evidence that permits independent offline computation, including per-account paired counts with opaque ordinal IDs. The policy ranks frequency. This study tests the value of pooling for discovery; actual compiler savings versus a frequency miner plus coding model require executable bindings, a verifiable task outcome, and independent evaluation of the alternatives. A common signature across harnesses represents syntactic agreement only.

Source: https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace

### Request-volume sensitivity

Before reading later partitions, also fix an optimistic request-count calculation. Count all observed model requests in the later unique sessions. For each catalogue, report twice its matching sessions divided by that request count, assuming both opening requests could be eliminated, zero replacement overhead and identical continuation. This bounds the two opening requests directly addressed by this policy under those assumptions. It does not bound all possible changes in model behavior or measure billing. Report the same calculation for every eligible opening without a catalogue.

### Exploratory change of unit

The registered primary unit is the session. As a separately labelled sensitivity, reset the opening on every observed user-triggered request, stopping a turn at the next user-triggered request. Apply identical support, ranking, comparison and bootstrap rules to these turns. Preserve distinct units, and count requests only inside the defined turns. An opening still needs two consecutive model steps with one successful visible Read per step. The source product can group unrelated tasks within one long-running session. This analysis tests that boundary choice. It was added after discovery and the launch of primary held-out acquisition.
