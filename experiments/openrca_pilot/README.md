# OpenRCA 2.0 development pilot

This development screen tests whether a diagnostic agent naturally repeats a read-only opening across model turns. The frozen cohort contains ten cases from each testbed. Selection sorts case identifiers by a salted SHA-256 within system, without using outcomes. The first seven per system are for discovery and the other three for development replay. Exclude all 30 from future calibration or testing. The balanced sample is not representative of the release mix.

The agent can batch tools, query all ten telemetry tables or use conventional log and span summaries. Each run gets six tool rounds and a final answer. All cases face the same prompt and tool catalogue. Labels, case IDs, manifest, environment and injection metadata are never sent. This is an adapted agent evaluation. Node names are graded as service identifiers. Report exact root-service set (required and alternative identities, permitting optional faults), mean directed-edge F1 over applicable cases, calls, turns, and failures. Fault kinds and prose are descriptive. Count all scheduled incidents. The comparison concerns service diagnosis and graph edges, not full benchmark accuracy.

Use the shipped prefix compiler on the 21 discovery and nine development groups, with no calibration or deployment. Require a two-call opening spanning two model decisions and support in five discovery groups. Examine actual argument grounding and refusals. A larger study requires competent baseline diagnoses and evidence of a reusable opening with attainable independent calibration support. No numerical competence threshold was specified. This pilot estimates feasibility, not superiority.

Operational amendment before any diagnosis: the OpenAI project returned HTTP 429 (project spend limit). Run the same cohort, prompt and tools on local Ollama Qwen2.5 14B at temperature zero, seed 142 and 16,384-token context, one case at a time. No paid requests are needed. The local model may differ from a frontier agent in diagnosis and batching.

### Reproduce

Use Python 3.12 with the project installed, PyArrow 26.0.1 and Requests 2.34.2. Fetch inputs from the [pinned dataset](https://huggingface.co/datasets/anon-ops/ops-lite/tree/581eba39d0bfd2d397eded6cd7cbe3303255521a). Use an empty data directory for a new run. The adapter sends only telemetry-derived results to localhost. Existing completed case files in the selected directory are reused when resuming an interrupted run.

```sh
python -m pip install -e . pyarrow==26.0.1 requests==2.34.2
python experiments/openrca_pilot/acquire.py /tmp/openrca-dev
ollama pull qwen2.5:14b
python experiments/openrca_pilot/run.py /tmp/openrca-dev
python experiments/openrca_pilot/analyze.py /tmp/openrca-dev
python -m pytest tests/unit/test_openrca_pilot.py
```

The compiler can replay the fixed span and log summaries and schema lookups. It treats the arbitrary SQL interface as a barrier because SQLite permits nondeterministic expressions. Tool errors and cases with incorrect answers remain in the trace inventory. Repeated calls in a single model response count as one decision round. Reported reductions from mining are potential reductions before calibration and execution.

The primary grader accepts a JSON object or a single fenced object as the whole answer. After the first answer contained prose followed by a JSON object, we added a separately reported sensitivity that also accepts a single fenced JSON block embedded in prose. The extraction rule uses no labels, and the original primary outcome remains the compiler input.

For a provider-free audit from the repository root, create an empty directory, unpack the retained runs and grader keys there, and recompute the report. The archive contains observed tool arguments, returned data, request usage and final answers; these include excerpts of the public Apache-2.0 dataset. The ten raw input tables for each case are fetched separately.

```sh
mkdir -p /tmp/openrca-audit
tar -xzf experiments/openrca_pilot/results/runs-and-labels.tar.gz -C /tmp/openrca-audit
python experiments/openrca_pilot/analyze.py /tmp/openrca-audit > /tmp/openrca-audit/report.json
cmp /tmp/openrca-audit/report.json experiments/openrca_pilot/results/report.json
```

The local model digest was `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6` on Ollama 0.21.2. To rebuild the archive and file hashes from a complete run, use `python experiments/openrca_pilot/retain.py /tmp/openrca-dev /tmp/openrca-retained`.

The two-round literal inventory separately counts exact successful tool arguments when arbitrary SQL is included. This diagnostic can reveal recurring SQL that the tool-level effect catalogue conservatively excludes. Identical SQL alone does not prove determinism. The initial user message is identical across incidents and contains no case-specific alert. Initial action recurrence is therefore easy for a handwritten bundle to reproduce. The first opportunity to test adaptive decisions comes after telemetry returns.
