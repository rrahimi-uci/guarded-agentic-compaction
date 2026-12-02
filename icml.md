# ICML 2027 submission-readiness review and revision plan

**Paper:** *From Traces to Guarded Programs: Evidence-Gated Compilation of Recurrent Agent Workflows* (GAC)
**Prepared:** 2026-12-02, from the repository at `origin/main` `e162d62`
**Target:** ICML 2027 main track. The abstract deadline is 2027-01-14 and the full paper is due 2027-01-22 (both AoE).
**Scope of this document:** planning only. No paper, code, experiment or result file was changed to produce it.

---

## 0. How to read this document

Each claim and piece of evidence carries one of the labels below.

| Label | Meaning |
|---|---|
| **[PRESENT]** | The current ICLR source (`paper/iclr/`) or a retained result file already shows it. |
| **[INFERRED]** | It follows from what is present but is not demonstrated as such in the paper. |
| **[COLLECT]** | New evidence is needed: an experiment, an analysis or a rewrite. |
| **[HYPOTHESIS]** | A proposed improvement or expected outcome. Treat it as a bet until the evidence arrives. |
| **[NARROW]** / **[REMOVE]** | The claim should be scoped down or deleted. |

ICML policy facts were read directly from icml.cc on 2026-12-02 (sources in §11). Where a 2027 page was missing, that is stated.

The comparison with accepted papers (§4) is **comparative evidence about reviewer expectations, not a recipe for acceptance**. Nothing in this plan should be read as an estimate of acceptance probability.

---

## 1. Executive summary

**Bottom line.** Submit the paper as **General**. As written, it would face the same objections that produced ICLR ratings of 1, 1 and 2. ICML's format makes those objections harder to answer:

- the main body is **8 pages**;
- reviewers "are not required to look at more than the first 8 pages";
- **no revised PDF can be uploaded during the author response**;
- a new **first-stage AC rejection** is notified by 2027-02-23.

The current 64-page PDF (10-page body plus 54 pages of appendix) relies on appendices and discussion-phase revisions to answer reviewers. That strategy does not transfer to ICML.

**What is strong and should be kept**

- A precise compile-or-refuse criterion. A program is admitted only if:
  - every argument is grounded;
  - every tool's effect is declared read-only;
  - the program starts at the agent's first step; and
  - an exact finite-sample bound on its violation rate passes.
- Paired live-provider measurements. Compiled 90/90 against baseline 89/90, with 58.7% lower cost.
- Unusually transparent refusal and negative evidence.
- End-to-end, unfiltered certificates across 11 repositories (3,560 groups), plus a time-forward cohort.
- Strong provenance and reproducibility discipline.

**What blocks acceptance today**

1. **The distinctive mechanism shows no measured value.** On every retained cohort:
   - statistical admission changed **no** compile-time decision (13 cohorts);
   - grounding changed one decision, and that change did not recur on fresh data;
   - recurrence-only replay matched GAC's accuracy with fewer requests;
   - hand-written programs matched GAC everywhere;
   - the learned score is constant within families.

   An ICML General reviewer judges significance against simpler alternatives. As things stand, the paper's own evidence says the guards and the gate add nothing measurable on its workloads.
2. **Novelty is now under pressure from ICML 2026 itself.** Agent JIT, EvoC2F, ToolPro, Tvcache, De-Linearizing Agent Traces (BPOP) and NSI all compile or replay agent tool behaviour with effect typing, gating and fallback. Most are not cited. The statistical side also has accepted precedents that are not cited: Conformal Thinking, B-PAC, Conformal Policy Control, RACER and FactTest. What remains distinctive is narrower than the paper claims: an exact finite-sample admission bound together with per-argument provenance and recorded refusals.
3. **The workloads look trivial to a reviewer.** The tasks are metadata classification and verbatim extraction from a pinned GitHub snapshot. There is no adaptive workload, and the method is restricted to initial read-only prefixes.
4. **The efficiency baselines are incomplete.** No baseline cuts requests *without* offline compilation, such as an LLMCompiler-style one-shot planner or a CodeAct-style code action. Those are the standard ICML comparators in this space.
5. **Presentation.** The text is dense, defensive and heavy with numbers. One reviewer said it "feels very LLM written". The ICML AI-disclosure rules also require stating how AI-assisted output was verified.

**Recommended strategy.** A strengthened resubmission (path A in `gac-expansion.md`), with three changes:

- **Narrow the central claim** to certified substitution. GAC automatically finds the deterministic read-only opening an engineer would write and admits it only under an exact finite-sample bound on substitution risk. It refuses elsewhere, and the cost of certification is support.
- **Run four cheap, sealed studies** (E1–E4, §8). They test whether the guards and the gate prevent real failures, whether the admission rule holds under realistic shift, and whether a planner baseline erases the savings. Two of them are provider-free. The two live studies are expected to cost well under USD 50 in provider spend.
- **Rewrite to 8 self-contained pages.**

There are explicit decision gates (§10). If E1/E2 find no setting where the guards or gate matter **and** the planner baseline matches the savings, the evidence does not support an ICML General submission. The plan then recommends deferring, not submitting.

**Hard administrative constraint.** The paper is still under ICLR 2027 review; decisions are due 2026-12-16. ICML 2027 desk-rejects papers "also in review… in other conferences". The ICLR submission must be **rejected or withdrawn before 2027-01-22**. Whether to withdraw is the author's decision.

---

## 2. Paper and source inventory

### 2.1 Which paper is the target, and why

The repository holds several builds of one paper. There are no competing papers.

| Artifact | Path | Role | Selected? |
|---|---|---|---|
| ICLR 2027 source (current) | `paper/iclr/main.tex`, `sections/`, `appendix.tex`, `tables/` | Latest manuscript. 10-page body, 64-page PDF (`paper/iclr/build/main.pdf`, copied to `upload/GAC_ICLR2027_revised.pdf`) | **Yes: primary review target** |
| As-reviewed ICLR PDF | `paper/reviews/openreview_submitted.pdf` (36 pp.) | The late-September version the ICLR reviewers saw | Used to interpret the reviews |
| Long-form article | `paper/tex/body.tex`, `article*.tex`, `paper/open_research/` | Earlier single-column and journal builds; named technical report | No: superseded; matters only for anonymity (§5.10) |
| Public named report | `_site/downloads/compiling-recurrent-agent-workflows.pdf` (GitHub Pages) | Non-anonymous preprint with the same title | No: anonymity constraint |
| Draft expansion section | `paper/iclr/sections/expansion_evidence_draft.tex` (not compiled into the build) | Census, funnel and pilot write-up | Used as evidence |

`paper/iclr/` is the target because the repository README names it "CURRENT paper". It also carries every post-review study (Nov 6–9 revisions), and it is the version whose claims the reviewer responses defend.

### 2.2 What was read

- **Main text, in full:** abstract, §1 Introduction, §2 Problem, §3 Method (including Proposition 1), §4 Setup, §5 Results, §6 Related work, §7 Discussion, §8 Conclusion, and the AI/Ethics/Reproducibility statements.
- **Appendix (selected sections):**
  - proof of Proposition 1 and Corollary 1, and the multiplicity accounting;
  - unfiltered end-to-end calibration across repositories, with its table;
  - continuation audit;
  - BIRD design and results;
  - "What is certified";
  - Extended Limitations (dependence, prologue, reuse-comparison scope);
  - fresh-workflow generalization (AWM);
  - additional optimization context and the design-property comparison table;
  - same-IR compiler funnel.
- **Main tables:** compiler decisions, primary results, AWM, refusal funnel, recurrence-only, certificate summary, evidence scope, prefix census, BIRD.
- **Reviews and responses:** `paper/reviews/ICLR-{1,2,3}.txt` (ratings 1, 1, 2), `Ans-general.txt`, and `ICLR_2027_Reviewer_Feedback_Final_Report_2026-11-06.md`.
- **Plans and evidence syntheses:** `gac-expansion.md` (hypotheses H1–H4, venue plan) and `paper/supplementary/expansion-evidence-synthesis.md` (census, funnel, live pilot and power arithmetic).
- **Repository facts:**
  - the repository is **public**;
  - about 20k lines of Python in `src/` and 67 test files;
  - 74 result directories under `paper/results/`;
  - 45 protocol files under `paper/supplementary/`.

**Not read line by line:** about 40 of the 54 appendix pages: the live-recovery, gate-extension, adaptive-gate, matched-reuse and prefix-census appendices beyond their headline tables, and the per-study protocols. No experiment was rerun and no number was re-derived for this review. Numbers are quoted from the manuscript and the retained summaries. The repository's own audit (`paper/reviews/audit.md`) is the re-derivation record.

### 2.3 The paper in one paragraph

GAC converts the recurring **initial read-only prefix** of a tool-using LLM agent into a deterministic program. The pipeline has six stages:

1. typed provenance: each argument needs a *witness*, either a constant or a bounded transform of entry state or an earlier result;
2. region mining and ranking;
3. a feasibility ceiling;
4. bounded synthesis over a 23-operator DSL;
5. guards and verifiers;
6. exact risk-gated admission: a Clopper–Pearson bound with a Bonferroni correction over an 11-point threshold grid. At α=0.05 and δ=0.1 this needs **at least 92 zero-violation groups**.

At runtime the agent dispatches the program or falls back to itself.

The evaluation covers:

- **GitHub workflows:** three families with 30 held-out records each, plus a cross-repository PR-outcome task;
- **unfiltered end-to-end calibration:** 11 repositories, 3,560 groups;
- **adapted AWM:** 1,344 fresh records;
- **BIRD text-to-SQL:** a live agent;
- **trace benchmarks with refusals:** NESTFUL, API-Bank, BFCL and AppWorld;
- **mechanism studies:** live recovery and drift;
- a prefix census;
- a same-IR compiler funnel with a live pilot.

---

## 3. ICML contribution-type recommendation

### 3.1 Recommendation: **General**

ICML 2027 defines General as contributions "naturally evaluated using the standard expectations for machine learning research", including "new methods, algorithms, empirical findings, conceptual insights, systems, applications, or combinations of these".

The paper's primary contribution is **a method and system** (the compile-or-refuse criterion and its admission rule) **plus empirical findings** about where it applies and what it saves. That is the combination General names.

**What General implies for this paper.** Reviewers will apply standard expectations: novelty against close prior work, significance against simpler baselines, and soundness of evaluation. The plan in §7–§8 targets exactly those, because General offers no shelter from the "does it beat simpler alternatives?" question.

The type also helps with scope. Under the ICML rule on "Requests for Additional Evidence", a reviewer should not require evidence "that would effectively require the authors to turn the submission into a different type of contribution". A General paper with a **stated scope** (initial read-only prefixes) can argue that adaptive or write-capable compilation is a different paper, *provided* the stated scope is defended on its own terms.

### 3.2 Why not the other types

| Type | Fit | Why it is less appropriate |
|---|---|---|
| **Concept and Feasibility** | Plausible on the surface: "a new idea plus feasibility evidence" | ICML requires "a **highly novel idea** with potentially broad significance whose full scope cannot reasonably be validated within a single paper", and says "the originality and significance bar… is high". Originality is this paper's *weakest* axis: Agent JIT, EvoC2F, ToolPro, TraceCompiler and PreAct overlap substantially, and the statistical rule is a fixed-grid learn-then-test instance. This type would put reviewers' focus there. The paper is also not limited by single-paper scope: its evaluation is extensive. The difficulty is incremental value, which this type does not excuse. |
| **Negative Results** | Partially. The paper has rigorous negative findings: admission never changed a decision on 13 cohorts; the guards bought no measured quality; verifiers were null or adverse under drift; trace benchmarks lack support; AppWorld's admitted program almost never dispatches under ReAct. | These findings are **secondary** to the method as the paper is framed. The type needs a finding "that changes our understanding of an important question" or "challenge[s] a widely held assumption". Most agent-compilation work does not use statistical gates, so showing that a gate adds little at n=92 overturns no widely held belief. Re-framing around the negative result would turn this into a *different paper*, with a high bar. It is a **conditional fallback** only (see §10, gate G2 outcome C), not the recommended type. |
| **Datasets, Evaluations and Benchmarks** | Weak. The prefix census and refusal funnels are evaluation-style analyses ("auditing… ML systems") | They support the method; they are not the primary contribution. No reusable benchmark or evaluation protocol is released as the main artifact. |
| **Application-driven** | Weak | GitHub triage is a test vehicle. The use case does not "substantially inform the problem formulation, methodology, data, constraints" beyond generic agent-cost reduction, and the method is domain-agnostic by design. |
| **Theory** | No | Proposition 1 is an exact binomial bound plus a union bound (the paper itself calls it "a fixed-grid instance of learn-then-test"). Corollary 1 is a restatement under frozen selection. No new theoretical result stands on its own. |
| **Position** | No | The paper reports accomplished work and does not argue for a viewpoint. A separate position paper ("agent optimizers should certify substitution") is conceivable but would be a different submission. |

### 3.3 Risks specific to submitting as General

- **R-G1:** "Hand-written programs match it" reads as no significance. *Mitigation:* §6.2 S1 (measure the automation value) and §9 positioning: certification applies to hand-written programs too, and GAC supplies discovery plus a certificate.
- **R-G2:** "Recurrence-only is as good" reads as the guards being unnecessary. *Mitigation:* E1/E2 (§8). If no harm is ever shown, the claim must be narrowed to *risk accounting*, not *risk reduction*.
- **R-G3:** "The tasks are toy metadata lookups." *Mitigation:* lead with the 11-repository end-to-end study and BIRD, report the feasibility frontier honestly, and state the read-only prefix scope in the title and abstract.
- **R-G4:** "Incremental over ICML 2026 compilers." *Mitigation:* M4, a design-property table in the main text and an explicit novelty statement.
- **R-G5 (two-stage review):** a page-1 abstract that leads with what is *not* claimed invites first-stage rejection. *Mitigation:* M2, put the positive, defensible claim first and gather limitations into one place.

---

## 4. Accepted-paper comparison

### 4.1 Method and caveats

- **Sample:** 16 accepted ICML papers from 2024–2026, plus 6 named briefly. Each title was checked against the PMLR volume indexes (v235 = ICML 2024, v267 = ICML 2025, v306 = ICML 2026). For the closest papers, the full text was read: experiments, baselines and limitations.
- **Contribution types:** none of these papers carries one. Types were introduced at NeurIPS 2026 and are new for ICML 2027. Every paper is therefore "not labelled"; all would most likely fall under General.
- **No review access:** OpenReview blocked automated access, so the column "evidence that appears important" is the **reviewer's-eye inference from paper content**, not from the reviews.
- **Oral and spotlight status** comes from the official icml.cc lists.
- **Rejected as not ICML:**
  - ASI (COLM 2025);
  - Agentic Plan Caching (NeurIPS 2025; ICML 2025 workshop only);
  - Learn-by-interact (ICLR 2025);
  - AFlow (ICLR 2025);
  - Trace (NeurIPS 2024);
  - GEPA (ICLR 2026);
  - RouteLLM (ICLR 2025);
  - AI Agents That Matter (TMLR 2025).

  Cite these at their correct venues.

### 4.2 Comparison table

| # | Paper (ICML year, status) | Main contribution | Evaluation / proof structure | Baselines and ablations | Evidence that appears important | Similarity / difference vs GAC | Lesson for the revision |
|---|---|---|---|---|---|---|---|
| 1 | **Agent JIT Compilation** (2026, poster) | Compiles a web-agent task into executable code; plans are checked against tool pre/postconditions; scheduler for parallel or hedged execution | 37 tasks over 5 apps (REAL + WebArena), 3 trials; paired Wilcoxon and bootstrap CIs | Browser-Use (± cache), Anthropic and OpenAI CUA, CUA+cache (same tools) | Large effects (10.4× speedup, +28% accuracy); fair-tooling ablation; candid limitations | **Closest analogue.** Compiles repeated behaviour, checks declared contracts, falls back. No statistical admission; not read-only | A small task set is acceptable **with** paired tests, CIs and a same-tools ablation. State the regime ("handled repeatedly") and amortize offline cost |
| 2 | **EvoC2F** (2026, poster) | Plan IR with effect and footprint annotations; provably sound parallelization; verification-gated skill admission | StableToolBench, τ-bench, ShortcutsBench; 3 backbones × 5 runs; 500-task continual run | ReAct, Toolformer-style, **LLMCompiler**, Planner-Execute, **CodeAct**; ablations without compiler, effects or verification | Standard benchmarks × models; strong baselines; component ablations; a soundness proposition | Shares effect annotations, gated admission and call reduction. Its gate is test-based, not finite-sample; it handles writes | Add **LLMCompiler/CodeAct-style** comparators. Add **without-effects** and **without-witness** ablations that show real failures |
| 3 | **ToolPro: Tool Programs as an Interface** (2026, poster) | Tool programs with explicit READ/WRITE effect types; exactly-once replay; fails closed to stepwise calling | 3 GitHub-hosted apps (read-only and read-write workflows, length N); 4 supplementary benchmarks | Stepwise MCP; ToolPro variants; no-replay ablation | Clear interface-level guarantee; systems realism; large latency and traffic cuts | Very close on effect typing and conservative fallback; goes **beyond read-only** | Cite and contrast. Report read-only and read-write separately. Name writes as future work with this precedent |
| 4 | **Tvcache** (2026, poster) | Stateful tool-value cache with longest-prefix matching during RL post-training | 3 workloads; hit rate up to 67%; reward not degraded | No-cache; argues naive (tool, args) caching is unsafe | Exactness by construction; practical speedups | Reuses recurring tool **prefixes**, but values for identical histories, not programs over new inputs | Use it to answer "this is just caching": GAC generalizes a *program* across inputs, which is *why* it needs witnesses and a gate |
| 5 | **Agent Workflow Memory** (2025, poster) | Induces reusable workflows from trajectories into memory | WebArena (812) and Mind2Web splits; 1,000+ tasks | Leading web agents; ablations of format, induction and online vs offline | Standard benchmarks at scale; SOTA; generalization splits | Used as a baseline in GAC (adapted, offline). AWM keeps every step a model decision | State exactly how the adaptation differs. Do not present AWM as an *efficiency* competitor; it optimizes accuracy |
| 6 | **LLMCompiler** (2024, poster) | Planner emits a DAG of function calls, executed in parallel | HotpotQA, Movie Rec., ParallelQA (new), Game of 24, WebShop | ReAct; OpenAI parallel function calling | Latency, cost **and** accuracy wins; a targeted new benchmark | Reduces model round-trips *without offline compilation*: the **missing baseline** | Add a one-shot planner arm (E4). Report latency, USD and requests together |
| 7 | **TroVE** (2024, poster) | Training-free induction of verifiable function toolboxes | 11 datasets; **human verification study** | Primitive-only, instance-specific, CREATOR/LATM-style | Verifiability *measured* with humans | Program induction from model behaviour; verifiability as an outcome | If "auditable programs" is claimed, measure it (optional U3) or drop the claim |
| 8 | **NSI: Lifting Traces to Logic** (2026, poster) | Traces to programs with control flow; symbolic failure diagnostics drive repair | ALFWorld, WebShop, TextCraft on GPT-4o | ReAct, Reflexion, ADaPT, programmatic-skill baselines | Standard benchmarks; induced programs shown | Traces→programs, aimed at accuracy; no guarantee | At least one widely recognized benchmark in the main text (BIRD qualifies); show the induced program |
| 9 | **Unified Routing and Cascading** (2025, poster) | Optimal routing and cascading strategies (theorems); cascade routing | RouterBench at noise levels; MMLU-Pro, GSM8k, SWE-Bench… | Threshold cascade, routing, interpolation | Theory + standard benchmark + **honest negative case** (SWE-Bench) | GAC's dispatch-or-fallback is a two-tier cascade | Present cost–quality **curves**, and state where the method does not help |
| 10 | **Anytime Safe PAC Efficient Reasoning (B-PAC)** (2026, poster) | Routes to a cheap model with anytime-valid control of loss under partial feedback | MATH, MMLU-Pro, BBH, Magpie; non-stationary streams | Offline LTT/UCB PAC, naive, IPS+Hoeffding, NoThinking… | Shows **heuristic baselines violate the risk target**; drift handled | Same shape: remove expensive calls under a certified loss bound | Show naive/unguarded rules **exceeding** α (E3). Discuss sequential monitoring |
| 11 | **Conformal Thinking** (2026, poster) | Risk-controlled early stopping and budgeting via LTT/UCB | 4 reasoning datasets × 4 models; **calibration n=50; 40 random splits**; calibration-size and shift ablations | Naive thresholding (violates target), uniform budget | Empirical validity across many splits; small-n framed as the point | Essentially GAC's statistical design | **Template for E3.** Realized violation vs α over resampled splits; naive vs corrected; ablate n; test shift |
| 12 | **RACER** (2026, poster; abstract only) | Set-valued routing with abstention and distribution-free misrouting-risk control | (abstract-level) | (not read) | Abstention presented as a guaranteed feature | Refusal ≈ GAC's "retire" | Report refusal/coverage rates as the price of the guarantee |
| 13 | **Conformal Factuality Guarantees** (2024, poster) | Conformal back-off of claims to certify correctness | FActScore, NQ, MATH, with **50 annotated inputs each**; coverage checked empirically | Random and ordinal scoring | Clean guarantee + empirical coverage plot | Trade-off between "how much is kept" and certified error | Small n is acceptable **if** validity is shown empirically. Add a tightness or power statement |
| 14 | **FactTest** (2025, poster) | Neyman–Pearson test of answer correctness; finite-sample type-I control; covariate-shift extension | ParaRel (+OOD), HotpotQA, WiCE, FEVER | Base, SelfCheckGPT, R-Tuning | Validity **and power** (type-II) analysis | Closest statistical cousin of the exact binomial gate | Report the gate's **power**: how often a safe program is refused at a given n |
| 15 | **Conformal Policy Control** (2026, **spotlight**) | A safe reference policy regulates an untested policy via conformal calibration; generalized CRC | Medical QA, constrained active learning, sequence design | CRC on monotonized losses; LTT | New problem framing; more general guarantees | The full agent is GAC's "safe reference policy" and the compiled program the "untested policy" | Consider framing admission as **policy control relative to the agent**; cite and contrast (binary loss, exact bound) |
| 16 | **TravelPlanner** (2024, spotlight) | Benchmark for real-world planning | 1,225 queries; hard/commonsense constraints; 0.6% pass for GPT-4 | Several prompting strategies × LLMs; failure analysis | Failure taxonomy + striking headline number | The refusal funnel is a similar diagnostic | Present "how much of real agent behaviour is certifiably compilable" as a headline diagnostic figure |

**Also verified (brief):**

- **BFCL** (ICML 2025). Cite the ICML version; the paper uses BFCL v4.
- **Towards a Science of AI Agent Reliability** (ICML 2026). Report run-to-run consistency.
- **De-Linearizing Agent Traces (BPOP)** (ICML 2026). Infers partial orders from traces and builds a compiled executor. **It must be cited and contrasted.**
- **Executable Agentic Memory for GUI Agent** (ICML 2026). Token-cost reduction with sample-complexity bounds; **cite**.
- **CodeAct** (ICML 2024). The baseline family for E4.
- **Prune 'n Predict** (ICML 2025). Conformal prediction for tool/API selection.
- Position papers:
  - ICML 2025: "Position: Scaling LLM Agents Requires Asymptotic Analysis with LLM Primitives";
  - ICML 2026: "Position: Preregister Experiments with AI Agents" (spotlight). It supports the paper's sealed-protocol practice and is worth citing.

### 4.3 What the comparison implies (comparative evidence, not a promise)

1. **Small evaluation sets were accepted** when validity was shown well: Agent JIT (37 tasks), ToolPro (3 apps), Conformal Factuality (50 per dataset), Conformal Thinking (n=50 calibration). The answer to "90 held-out records" is the right *analysis*, not necessarily more tasks: paired CIs, resampled validity, and ablations of calibration size and shift.
2. **Effect typing, fallback and gated admission are no longer novel at ICML.** They appear in ToolPro, EvoC2F and Agent JIT. GAC's defensible novelty is the **exact finite-sample bound on substitution risk**, the **per-argument witness requirement**, and the **measured refusal frontier**. The paper must say this explicitly and cite the 2026 work.
3. **Certified-efficiency papers earn their guarantee** by showing that uncorrected or heuristic rules **violate** the target (B-PAC, Conformal Thinking). GAC currently shows the reverse: no rule violates anything on its cohorts. E1–E3 exist to close this gap.
4. **Efficiency papers include planner or code-action baselines** (LLMCompiler and CodeAct in EvoC2F) and report requests, latency and USD together, often as curves.

---

## 5. Detailed review findings

### 5.1 Strengths to preserve and emphasize

| Strength | Evidence | Status |
|---|---|---|
| A precise, checkable compile-or-refuse criterion (grounding Eq. 1, effect admissibility, position invariant Eq. 2, exact admission Eq. 5) | §2–§3, Alg. 1–4 | [PRESENT] |
| Paired, same-record live comparisons of the unchanged agent, the compiled program and a hand-written program | Table 2: 90/90 vs 89/90 vs 90/90; 66.6% fewer requests, 58.7% lower cost | [PRESENT] |
| **Unfiltered, author-unit end-to-end certificates** (the reviewers' main soundness request) | 11 repositories, 3,560 groups: compiled 3,510, unchanged 3,507, hand-written 3,504; two repositories retired by the rule | [PRESENT], appendix only. **Promote to the main text** |
| Time-forward certificate after a snapshot change | 132 post-cutoff groups, 0 misses, bound 0.0173 (90%, single rule); the old artifact abstains 60/60 on the new snapshot | [PRESENT] |
| Recorded refusals with stage-level reasons | NESTFUL/API-Bank/BFCL retire on support (n_max 26/8/15 vs 92); the BFCL "getter that writes" is blocked by the effect barrier | [PRESENT] |
| Transparency about adverse results | Recurrence-only ties; godot 393 vs 399; drift null or adverse; learned gate null | [PRESENT]. A strength, but *too dominant in the framing* |
| Model and provider re-discovery | The same programs re-derived from gpt-6-luna and claude-sonnet-5 traces on 2/3 families; backlog refused | [PRESENT] |
| Reproducibility discipline | Sealed protocols, pinned manifests, scripted tables, raw results, anonymizing builder | [PRESENT] |

### 5.2 Critical gaps that could prevent acceptance

1. **No demonstrated incremental value of the distinctive mechanism.**
   - [PRESENT] negative evidence:
     - funnel: admission changed 0 of 13 cohort decisions; grounding changed 1;
     - live pilot: GAC 65/65, unguarded replay 63/65 (p=0.50);
     - recurrence-only ties on 30/30 with one fewer request;
     - full, support-only and deterministic routing are identical on 2,724 cases.
   - [COLLECT] a setting where removing grounding, the effect barrier or the bound produces measurable violations (E1/E2), or else narrow the claim.
2. **Missing standard efficiency baseline.** Nothing reduces requests without offline compilation (an LLMCompiler/ReWOO-style planner or a CodeAct-style code action). [COLLECT] E4.
3. **Novelty against ICML 2026 work is not established.**
   - Already cited: Agent JIT, EvoC2F and NSI.
   - **Not cited:** ToolPro, Tvcache, BPOP, Executable Agentic Memory, Conformal Thinking, B-PAC, Conformal Policy Control, RACER, FactTest, Conformal Factuality, and the routing/cascade work.
   - [COLLECT] a related-work rewrite and an explicit novelty statement (M4).
4. **ICML format incompatibility.** The 10-page body and 54-page appendix carry essential evidence: the unfiltered end-to-end study, the funnel and the certificates scope. ICML reviewers need not read appendices, and no revised PDF is possible during rebuttal. [COLLECT] an 8-page self-contained rewrite (M2).
5. **Dual submission.** The paper is under ICLR review until at least 2026-12-16. [COLLECT] a resolved ICLR status before 2027-01-22 (M1).

### 5.3 Important but addressable weaknesses

- **Certified event ≠ deployment quality.**
  - The primary 92-group certificates are *replay* bounds on a pinned snapshot. There, the argument pattern is invariant and violations cannot occur (Extended Limitations: "that event has no empirical support").
  - The end-to-end certificates exist but bound *absolute* failure. They count the model's own excerpt errors (47 of 50 violations are non-verbatim excerpts, at a rate similar to the unchanged agent's).
  - [COLLECT] make the **end-to-end certificate primary**, and add a paired *excess-loss* (substitution-regret) version. Pooled compiled-only misses are 37/3,560 against 40 baseline-only. [INFERRED] from the b/c columns.
- **The learned score q and the 11-point grid add complexity without effect.** q is constant within families; at |K|=92 only full coverage is certifiable; the grid raises the floor from 45 or 59 to 92. [NARROW] Remove q from the method description and present a single pre-registered rule for new studies. Report the registered grid only where it was the registered rule.
- **Multiplicity.** Two families calibrated m=2 candidates (adjusted bound 0.0569 > 0.05). The repair protocol was infeasible because the snapshot pool was exhausted. [PRESENT, disclosed] Keep the disclosure in the main text. For new studies, freeze one candidate (Corollary 1).
- **Independence unit.** Counting days or authors as units retires all primary families (Table `effective_units`). The multi-repo study uses authors as units, and day-level sensitivity was not run. [COLLECT] day-cluster sensitivity on the 3,560-group study (S4).
- **Post hoc amendment.** Amendment 3 (seven repositories) was registered after the first four results were seen. [PRESENT, disclosed] Keep the label, and report the registered stage as primary.
- **BIRD protocol deviation.** The condition order was not rotated as registered; the comparison is against a warm repeat; the cost saving is only 6.3% pooled despite 44.9% fewer requests; the schema-first design is *prescribed*. [NARROW] Disclose all four in the main text and lead with cost.
- **AWM comparison.** The adaptation is offline and transported ("Software, Issue triage, github" header for every family); AWM's native browser setting was not reproduced; AWM is an accuracy method. [NARROW] Present it as a reuse/accuracy comparator, not as efficiency evidence against a competitor.

### 5.4 Lower-priority improvements

- Measure run-to-run consistency over repeated live runs (Agent Reliability, ICML 2026).
- Use cost–quality curves rather than single operating points.
- Add a human audit of compiled programs if "auditability" is claimed (TroVE). Otherwise drop the claim.
- Add a short asymptotic statement on model-call counts (Meyerson et al. position paper).
- Extend the discussion of sequential or anytime-valid monitoring (B-PAC).

### 5.5 Claims ledger: unsupported, overstated or insufficiently evidenced claims

| Claim (current wording or location) | Status | Action |
|---|---|---|
| "GAC automates that step under explicit guards" (abstract) | [PRESENT], fair | Keep. Never revert to "safely" |
| Guards and admission are the distinctive contribution (intro, contribution 1) | [PRESENT] as design; value **not** evidenced | [NARROW] unless E1/E2 succeed: "accounts for and bounds risk", not "reduces risk" |
| "read-only openings of two or more calls start 4–41% of released trajectories" (intro) | [PRESENT] but it uses the *ungrounded* RO≥2 share; the grounded share is 1.9–16.6% (excluding NESTFUL gold) | [NARROW] report the grounded share as eligibility |
| 90/90 vs 89/90 "similar accuracy" | [PRESENT]. McNemar p=1; equivalence *not* established | Keep the wording; add the CI on the difference in the main text |
| Five of six AWM cells noninferior at 5 points | [PRESENT], under a "research tolerance" margin | [NARROW] state that only 2 cells pass at 2 points and none at 1; position AWM as an accuracy comparator |
| BIRD "where GAC helps" | [PRESENT]. 97 vs 94 (p=0.45); trails warm reruns on a second model and on train; 6.3% cost | [NARROW] "compiles a prescribed schema-first opening on 26/31 databases with similar accuracy and ~45% fewer requests, 6% lower cost" |
| 810-episode pooled "1/270 compiled-only failures" (Discussion) | [PRESENT], pooled across six heterogeneous studies with an i.i.d. assumption | [REMOVE] from the main text, or report per study |
| Learned / graded selection | Already disclaimed | [REMOVE] q from the method section entirely; mention it in the appendix only |
| Lifecycle (rollback, kill switch) | Implemented; renewal policy unevaluated | [NARROW] to one sentence plus the time-forward abstain-and-recompile result |
| "Success is recovering the hand-written program safely, not beating it" | [PRESENT], honest; reads as low significance to a General reviewer | Reframe (§9): discovery *and* certification; certification applies to hand-written programs too |
| Mechanism (scope guard +8.8 points) | [PRESENT], on *constructed* requests | Keep as mechanism evidence, labelled "constructed" |
| Verifiers protect against drift | [PRESENT] negative: null, or adverse at 39/60 silent wrong in both arms | Do not claim. Report as a limitation |

### 5.6 Missing experiments, baselines, ablations, theory, error analysis and reproducibility details

- **Baselines:** one-shot planner (LLMCompiler/ReWOO-style) and/or CodeAct-style single code action [COLLECT, E4]; provider prompt caching as a cost-only baseline [COLLECT, cheap, optional].
- **Ablations:** the *without-witness* (recurrence-only), *without-effect-barrier* and *without-bound* (support-only) policies on **all** substrates, not only the 13 GitHub cohorts [COLLECT, E1]. A forced run of divergent candidates [COLLECT, E2].
- **Statistical validity and power of the gate:** realized violation vs α across resampled and time-ordered splits; naive vs support-floor vs exact rule; calibration-size ablation; leave-one-repository-out shift [COLLECT, E3].
- **Theory:**
  - a short power statement: the probability of admitting a program with true rate r at n groups, which is just the binomial CDF;
  - the n floor as a function of (α, δ, m);
  - optionally, the excess-loss certificate.

  All are elementary [COLLECT, writing only].
- **Error analysis:** a taxonomy of the 50 end-to-end violations (excerpt/title/outcome) and of every refusal by stage. This exists in pieces [PRESENT]; consolidate it into one main-text figure or table [COLLECT].
- **Reproducibility:** an anonymized artifact on a frozen branch; a regeneration script for every main-text number; pinned model strings with a statement on model-deprecation risk; raw provider outputs retained [PRESENT, mostly]. Package and anonymize it [COLLECT].

### 5.7 Dataset construction, leakage, held-out evaluation, statistics and generalization

| Issue | Finding | Action |
|---|---|---|
| Outcome-filtered calibration (R1, R2) | The primary cohorts used exact-trace filtering; three excluded records pass the deployed guard; the unfiltered-population claim was withdrawn [PRESENT] | Make the **unfiltered** multi-repo study the primary certificate evidence |
| Development vs held-out | The GitHub held-out sets are sealed. BIRD dev questions are public and BIRD-train databases were used for development. AppWorld/AgentHop development tasks are "exposed" [PRESENT] | Label every result as development, sealed held-out or fresh/post-cutoff in one main-text table (there is an evidence-scope table; extend it) |
| Contamination | Public GitHub records and BIRD may be in model pretraining data; this matters little for exact-copy contracts but should be stated | One sentence in Limitations [COLLECT] |
| Snapshot pinning | Savings are per snapshot; artifacts abstain on a new snapshot; break-even 411/183/181 episodes [PRESENT, appendix] | Move break-even to the main text (S2) |
| Statistical power | 30 pairs detect only a comparator miss rate of about 25% at 80% power; 65 pairs about 12% [PRESENT, synthesis §5] | State the power next to every "no difference" claim |
| Pre-registration | Protocols are in-repo, git-timestamped and author-held; no external registry [PRESENT] | State this plainly; cite "Position: Preregister Experiments with AI Agents" (ICML 2026) |
| Generalization | One snapshot family (GitHub), plus BIRD; two to three models; no adaptive task | State the scope in the title and abstract; do not imply general agent workflows |

### 5.8 Novelty and positioning risks

- **The closest accepted work is ICML 2026 itself** (Agent JIT, EvoC2F, ToolPro, BPOP, Tvcache, NSI, Executable Agentic Memory). An ICML 2027 reviewer pool will contain their authors and readers.
- **TraceCompiler** (arXiv 2608.02680, Aug 2026) and **PreAct** (arXiv 2606.17929) predate the deadline by more than two months, so they are prior work, not concurrent (ICML: "less than two months before the full-paper deadline" is concurrent).
- **The statistical rule is textbook** (Clopper–Pearson with LTT). Novelty must come from *the problem formulation*, i.e. certified substitution of model decisions by programs with grounded arguments, and from the empirical finding about **what certification costs** (independent support), not from the inequality.
- **"It's caching"** (Tvcache, plan caching) and **"it's what an engineer writes"** (R2) are the two dismissals to pre-empt in the introduction.

### 5.9 Clarity, organization and presentation

- **Density.** The abstract contains about 20 numbers and 5 hedges. Reviewers rated presentation 2/2/3, and R1 called the introduction "very LLM written".
- **Jargon.** GRC, PATG, family/candidate/artifact/region/prefix, "retire" and "compaction" appear before the reader needs them. Cut the terminology paragraph to what §3 uses.
- **Structure.** Results interleave caveats with findings. Move to: one headline table, one certificate table, one "what the guards do" table and one refusal-frontier figure, with all limitations in a single section.
- **Running example.** Issue #4420 is good but arrives without context (R1). Introduce the task in one sentence first.
- **The AI-use statement** must, under ICML 2027 rules, say *how AI-assisted outputs were verified*. The current statement says AI drafted text and helped design experiments and scripts, so verification must be described.

### 5.10 Compliance and anonymity facts specific to this repository

- **The repository is public** and contains the named technical report (same title), the ICLR reviews and the author responses. ICML allows preprints, but "the submitted version must not refer to the non-anonymized version", and links to non-anonymized repositories are prohibited. **Do not** cite the GitHub Pages site or the repository. Use an anonymized code archive or an Anonymous GitHub mirror on a branch frozen at the deadline.
- **The ICLR OpenReview forum** will remain public. ICLR's policy on de-anonymizing rejected papers was **not checked** for this document; check it.
- **Hallucinated references are a desk-reject ground.** The bibliography cites many 2026 arXiv preprints. Every entry must be verified to exist with the cited title, authors and venue (M8). EvoC2F and Agent JIT are already cited correctly as ICML 2026.

---

## 6. Gap and risk register

Severity ratings: **H** could cause rejection; **M** is likely to lower scores; **L** is polish. Likelihood is the author-side judgment of how likely ICML reviewers are to raise the issue if it is not addressed.

| ID | Gap / risk | Sev. | Likelihood | Mitigation (plan item) | Residual after mitigation |
|---|---|---|---|---|---|
| K1 | Guards and gate show no measured value | H | Very likely (raised by R2) | E1, E2; narrow claim if null (M5, M3) | **High if E1/E2 are null.** The paper then rests on automation plus certification accounting |
| K2 | Hand-written program ties | H | Very likely | Reframe: discovery + certificate; quantify authoring/maintenance (S1) | Medium: a significance judgment the plan cannot remove |
| K3 | Tasks are simple metadata lookups | H | Likely | Lead with the 11-repository unfiltered study and BIRD; scope statement | Medium–high: no adaptive workload before Jan 22 |
| K4 | No planner/code-action baseline | H | Likely | E4 (M7) | Low–medium; depends on the E4 result |
| K5 | Novelty vs ICML 2026 compilers | H | Likely | M4 | Medium |
| K6 | 8-page limit; appendix-dependent evidence | H | Certain | M2 | Low if executed |
| K7 | Dual submission with ICLR | H (desk reject) | Certain if not resolved | M1 | None once resolved |
| K8 | Anonymity breach via public repo or named report | H (desk reject) | Possible | M1 | Low |
| K9 | Hallucinated or incorrect references | H (desk reject) | Possible (many 2026 preprints) | M8 | Low |
| K10 | Certificate is replay-only or absolute loss | M | Likely (R1, R2) | End-to-end primary + excess loss (M6, S3) | Low |
| K11 | Validity of the gate not shown empirically; power not reported | M | Likely | E3 (M6) | Low |
| K12 | Independence and clustering | M | Likely (R3) | Day-cluster sensitivity; time-ordered split (S4) | Medium: an assumption, not a fact |
| K13 | Learned score and grid complexity | M | Likely | Remove from main (M3) | Low |
| K14 | Prose reads as machine-generated | M | Likely (R1) | Human rewrite plus mock review (S9) | Low–medium |
| K15 | First-stage AC rejection | H | Possible | Page-1 claim discipline (M2) | Medium |
| K16 | Model deprecation (gpt-5.6-luna etc.) hampers reproduction | L–M | Possible | Retain raw outputs; state pinned strings and dates (S8) | Low |
| K17 | Provider spend or fresh-record pool exhaustion | L | Possible (pools exhausted before) | Use post-cutoff pools; compute availability before sealing | Low |
| K18 | Read-only prefix scope judged too narrow | M–H | Likely | Census-based scope argument; writes as future work (ToolPro precedent) | Medium: inherent to the method |

---

## 7. Prioritized revision plan

### 7.1 Must fix before submission

**M1. Submission compliance: dual submission, anonymity and ICML 2027 format**

- **Problem.**
  - The paper is under ICLR review.
  - The repository and a named report are public.
  - The source uses ICLR style, 10 pages and an ICLR AI-use statement.
- **Why reviewers or the PCs care.** These are desk-rejection grounds: dual submission, anonymity, page limit and format. A missing reciprocal reviewer also causes desk rejection.
- **Change.**
  - Resolve the ICLR status (decision 2026-12-16, or withdrawal) before 2027-01-22.
  - Port to `icml2027.sty` and keep the body at 8 pages or fewer.
  - Add an Impact Statement and an AI Disclosure Statement that meets the 2027 policy: uses, *how outputs were verified*, and anything material to reproduction.
  - Anonymize the code link.
  - Designate an eligible reciprocal reviewer.
  - Register the abstract by 2027-01-14. **The author list freezes at that point.**
- **Work needed.** A compliance checklist pass, plus `pdftotext`/`pdfinfo` anonymity checks like those in `paper/iclr/README.md`.
- **Evidence of completion.** A signed-off checklist in a short `paper/icml/README.md` (to be created later, not by this plan). The ICLR status is recorded. The PDF has 8 or fewer body pages, carries ICML style, and has no identifying metadata or links.
- **Dependencies.** The ICLR decision and the author's choice. The ICML Dec 15 process update.
- **Effort.** 1–2 person-days.
- **Risks.**
  - ICML announces process changes on Dec 15.
  - The ICLR outcome could be an accept (unlikely given the 1/1/2 ratings). In that case **do not submit**.

**M2. Rewrite into an 8-page, self-contained, claim-first paper**

- **Problem.** Essential evidence sits in appendices. The abstract and introduction lead with caveats. The text is dense.
- **Why reviewers care.** Reviewers need not read appendices. First-stage ACs judge mostly from the abstract and page 1. No revised PDF is allowed during rebuttal.
- **Change.** Restructure to the outline in §9.4:
  - one positive central claim;
  - three contributions;
  - four main exhibits: the headline table, the certificate table, the "what the guards do" table and the refusal-frontier figure;
  - one Limitations section.

  Move the gate extension, adaptive gates, HMDA, prologue, live recovery detail and the learned score to the appendix or cut them.
- **Work needed.** A full rewrite *by the authors*, not machine-drafted, given R1's comment and ICML's disclosure rules. Then two independent mock reviews.
- **Evidence of completion.**
  - A reader unfamiliar with the work can state the contribution after page 1.
  - Every number in the abstract appears in a main-text table.
  - The body is at most 8 pages, and no main claim depends on an appendix.
- **Dependencies.** E1–E4 results (gate G2) to fix the central claim.
- **Effort.** 8–12 person-days, spread across the holidays.
- **Risks.** Over-cutting the limitations can read as overclaiming. Keep them in one compact section.

**M3. Narrow overstated claims and simplify the method**

- **Problem.** Several claims exceed the evidence (§5.5). The learned score and grid add complexity with no effect.
- **Why reviewers care.** R2 and R3 penalized exactly these. ICML asks that "all claims must be clearly stated and supported".
- **Change.** Apply the §5.5 ledger.
  - Present admission as a single exact rule with a frozen candidate.
  - Keep the registered grid only where it was registered, labelled.
  - Delete q from the method section.
  - Replace "4–41%" with the grounded share.
- **Work needed.** A rewrite, plus one regenerated table of grounded shares from `paper/results/prefix_census/`.
- **Evidence of completion.** Every ledger row is resolved, and a claims-to-evidence index exists (the repository already has `claims_evidence_index.tex`; reduce it to the main-text claims).
- **Dependencies.** M2.
- **Effort.** 2–3 person-days.
- **Risks.** Changing the admission rule *for old data* would be a forking path. Do not re-admit or retire retained artifacts under a new rule; report the new rule only for new sealed studies.

**M4. Novelty positioning against ICML 2026 compilers and the risk-control literature**

- **Problem.** The closest accepted work is uncited or under-contrasted (§5.8).
- **Why reviewers care.** Originality is scored separately on the 2027 form, and reviewers will know the ICML 2026 papers.
- **Change.**
  - Cite and contrast ToolPro, Tvcache, BPOP, Executable Agentic Memory, Agent JIT, EvoC2F, NSI, TraceCompiler and PreAct.
  - On the statistical side, cite LTT, Conformal Thinking, B-PAC, Conformal Policy Control, RACER, FactTest and Conformal Factuality.
  - Move a reduced **design-property table** into the main text with these columns: compiled unit, admission evidence, open arguments at run time, effects, refusal reporting.
  - Add one explicit novelty sentence (§9.3).
- **Work needed.** A literature pass, with each property cell backed by a quote, following `paper/iclr/notes/compiler_comparison_2026-11.md`.
- **Evidence of completion.** All listed works are cited with correct venues, and each property cell has a page reference in the notes file.
- **Dependencies.** None.
- **Effort.** 3–4 person-days.
- **Risks.** Contrasts can be mis-stated. Keep each cell to "as stated in the paper".

**M5. Show what grounding, the effect barrier and the bound buy: E1 + E2**

- **Problem.** The paper's own funnel and pilot show no measured value from the distinctive mechanism.
- **Why reviewers care.** R2: "evidence-gated admissibility, rather than deterministic execution alone, is the paper's central distinguishing contribution", and it is unestablished. Accepted certified-efficiency papers show that the uncorrected rule fails (B-PAC, Conformal Thinking).
- **Change.** Run E1 (provider-free funnel on all substrates) and E2 (sealed live forced run of divergent candidates). Details are in §8.
- **Evidence of completion.**
  - A main-text table listing, per substrate, the candidates each policy admits and the replay-wrong rate on held-out traces.
  - A live table for at least one divergent candidate, with accuracy and cost vs the unchanged agent and vs GAC's fallback.
- **Dependencies.** The shipped compiler policies from `compiler-funnel-protocol.md`; BIRD and the trace corpora already retained.
- **Effort.** E1 3–5 person-days; E2 3–5 person-days plus under USD 20.
- **Risks.**
  - E1 may again show no divergence. **That is a result to report.** It triggers the narrowing at gate G2.
  - E2 needs a divergent candidate that can be dispatched live. BIRD's standard design is the leading candidate [HYPOTHESIS]: recurrence-only would bind a modal table set that grounding refuses.

**M6. Validity, power and shift evidence for the admission rule: E3**

- **Problem.** The certificate is asserted, not empirically stress-tested. Its power, meaning how often a good program is refused at a given n, is not reported.
- **Why reviewers care.** R3 asked for this directly. FactTest, Conformal Thinking and Conformal Factuality all show validity and/or power.
- **Change.** Run E3 (§8). It is provider-free and uses the 3,560 + 760 + 132 retained end-to-end labels.
- **Evidence of completion.** One main-text figure: realized violation among admitted programs vs α, for the naive, support-floor and exact rules, across n and across time-ordered and leave-one-repository-out splits. One power curve.
- **Dependencies.** `paper/results/github_multirepo*` and `time_forward/` labels. Retained creation dates and authors are in `calibration_cluster_rows.json` and the study files.
- **Effort.** 3–4 person-days.
- **Risks.** Within-repository random resampling makes validity nearly hold by construction, and a reviewer may call it tautological. The **time-ordered** and **cross-repository** splits are the informative part; lead with them.

**M7. Add a non-compiling request-reduction baseline: E4**

- **Problem.** The 66–75% request reduction is compared only with a ReAct-style agent that makes one request per tool step.
- **Why reviewers care.** LLMCompiler and CodeAct are the standard comparators for orchestration efficiency at ICML (used in EvoC2F). A planner that issues all reads in one request may capture most of the savings with no offline work.
- **Change.** Run E4 (§8) on the three GitHub families (fresh or post-cutoff records) and on BIRD schema-first.
- **Evidence of completion.** The planner arm appears in the headline table, with exact contracts, requests, tokens, latency and USD, plus paired tests against GAC.
- **Dependencies.** The agent harness (`openai-agents`); a sealed protocol.
- **Effort.** 3–4 person-days plus under USD 20.
- **Risks.**
  - The planner may match GAC's savings. In that case reframe: GAC removes *all* model requests for the opening and supplies a certificate, while the planner's correctness is uncertified. Report it honestly either way.
  - The planner may lose accuracy, which favours GAC [HYPOTHESIS].

**M8. Reference and citation audit**

- **Problem.** Many 2026 arXiv citations; ICML desk-rejects for hallucinated references.
- **Change.** Verify every bibliography entry (title, authors, venue, year, arXiv ID) against the source. Fix venues (for example, cite BFCL as ICML 2025, AWM as ICML 2025, and the not-ICML papers at their real venues).
- **Evidence of completion.** A checked list (bib key → URL → verified date).
- **Effort.** 1–2 person-days.
- **Risks.** None.

**M9. Statistical reporting consistency in the main text**

- **Problem.** CIs, power, multiplicity and pre-registration status are scattered across appendices.
- **Why reviewers care.** Soundness was rated 1, 1 and 2.
- **Change.** Every main-text comparison reports:
  - the point estimate with a paired 95% CI;
  - the exact test;
  - the denominator;
  - registered vs post hoc status;
  - the power at that n (one sentence or footnote).
- **Evidence of completion.** Every main-text table caption names its unit, test, CI and registration status.
- **Effort.** 1–2 person-days (the scripts exist: `iclr_revision_statistics.py`).
- **Risks.** None.

### 7.2 Strongly recommended

**S1. Quantify the value of automation over hand-writing**

- **Problem.** "Hand-written also gets 90/90" reads as zero value.
- **Why reviewers care.** R2: "the value of automatically discovering and maintaining such workflows remains unquantified".
- **Change.** Report the following:
  - **[PRESENT]** The number of programs GAC produced without human input: 3 families, 11 repositories, 26 BIRD databases, and a re-derivation after the snapshot change.
  - **[PRESENT]** The time-forward lifecycle: the old artifact abstains 60/60; it is recompiled and re-certified automatically.
  - **[COLLECT]** Logged author time to write and verify each hand-written program. If no log exists, state that it was not measured. Do not estimate after the fact.
  - **[COLLECT, writing]** Hand-written programs **also need certification**. They miss contracts too (3,504/3,560), and GAC's admission rule applies to them unchanged. Report the hand-written arm's own end-to-end bound from the existing data [INFERRED: computable from retained labels].
- **Evidence of completion.** A short "automation and lifecycle" paragraph and a table row.
- **Effort.** 1–2 person-days.
- **Risks.** The automation value stays modest on homogeneous workflows. Be explicit about this as a scope fact (the *certification-volume tension* in §9.5).

**S2. Cost accounting in the main text**

- **Change.** Report absolute USD per 1k episodes, latency, requests and tokens. Put discovery and calibration cost and the break-even points (411/183/181 episodes) in the main text, plus one cost–quality plot per workload.
- **Why.** Accepted efficiency papers report all three together (LLMCompiler, Agent JIT). Break-even is the honest frame for offline compilation.
- **Effort.** 1 person-day (data are present).

**S3. Excess-loss (substitution-regret) certificate alongside absolute loss**

- **Change.** Define L_ex = 1{compiled fails ∧ baseline succeeds} on paired calibration groups. Report the exact bound pooled and per repository from the 3,560-group data.
- **Why.** It certifies what "substitution is safe" means, separating model error from compilation error (47/50 violations are excerpt copy errors that the baseline also makes).
- **Caveat.** It is computed after the fact on retained data and must be labelled post hoc. A registered version requires a new sealed study.
- **Effort.** 1 person-day.

**S4. Dependence sensitivity on the primary certificate study**

- **Change.** Recompute the 3,560-group bounds with **creation day** and **week** as cluster units (max-violation per cluster). Add the time-ordered split from E3.
- **Why.** R3 raised it, and the paper itself says day-level sensitivity was not run for the multi-repo study.
- **Effort.** 0.5–1 person-day.
- **Risks.** Some repositories may retire at the day level. Report it.

**S5. Error and failure analysis in one place**

- **Change.** Put in one main-text table:
  - the 50 end-to-end violations by type (47 excerpt, 3 title, 0 outcome);
  - refusals by stage across all substrates;
  - the four drift studies' outcomes.

  Add one feasibility-frontier figure: share of trajectories with a grounded read-only opening, then share with family support ≥ floor, then share admitted, per corpus.
- **Why.** TravelPlanner-style diagnostics are valued. This converts the "negative" evidence into a scientific finding about *where certified compilation is possible*.
- **Effort.** 2 person-days.

**S6. Re-scope the AWM comparison**

- **Change.** Present AWM as an accuracy-oriented reuse baseline. State the adaptation differences in the main text. Report the 2-point and 1-point margin outcomes, and keep the 8,172-episode detail in the appendix.
- **Effort.** 0.5 person-day.

**S7. BIRD disclosure and cost framing**

- **Change.** In the main text, state:
  - the order-rotation deviation;
  - the warm-repeat comparison;
  - the 6.3% cost saving;
  - that the schema-first opening is prescribed;
  - that the standard design retires on 5/5.
- **Effort.** 0.5 person-day.

**S8. Reproducibility package**

- **Change.**
  - An anonymized archive or Anonymous GitHub branch frozen at the deadline.
  - A `make`-style entry point that regenerates every main-text table from retained raw outputs without provider calls.
  - Model strings, SDK versions and rate-card dates.
  - A deprecation statement.
  - A data licence and privacy note: public usernames and text appear in GitHub records.
- **Why.** ICML: "Reproducibility of results and easy availability of code will be taken into account."
- **Effort.** 2–3 person-days (the anonymizing builder exists).

**S9. Human rewrite and two mock reviews**

- **Change.** Have the authors rewrite the abstract, introduction and conclusion by hand. Have two readers outside the project review the draft against the ICML 2027 review form (Soundness, Presentation, Significance, Originality). One should act as a "first-stage AC" reading only page 1.
- **Effort.** 2 person-days of reviewer time plus revision.

### 7.3 Useful if resources permit

- **U1.** τ-bench interior-region study. H1 passed narrowly: support 96 against a floor of 92. This needs the M1a interior-boundary work (8–12 person-days) plus a labelling path, so it is **not feasible before Jan 22**. Hold it for a later venue.
- **U2.** Second-provider replication of E2/E4.
- **U3.** A small human audit of compiled programs vs raw traces (TroVE precedent). Needed only if "auditability" stays in the claims.
- **U4.** A discussion and small simulation of sequential or anytime-valid re-certification under drift (B-PAC precedent).
- **U5.** Repeat-run consistency: 3 repeats on 30 records per family.
- **U6.** Provider prompt-caching cost baseline.

### 7.4 Optional polish

- Rename internal acronyms (GRC, PATG) or drop them from the main text.
- Single-column figures redrawn for ICML's two-column format.
- An optional title adjustment to state scope, e.g. "*Certified Substitution of Recurrent Read-Only Agent Prefixes*". It is not required by policy.
- A notation table in the appendix.
- Consistent use of "group", "record" and "episode".

---

## 8. Experiment and evaluation plan

All new studies follow the repository's existing discipline:

- a protocol sealed by git commit **before** any provider call;
- one frozen candidate per population (Corollary 1);
- sampling before any outcome filter;
- failures counted, never retried or replaced;
- results reported whatever they show.

Every new results directory with record rows must be added to the three post-sealing skip lists (`POST_SEALING_STUDIES`, `excluded_paths`, `POST_SEALING_MARKERS`), or the sealed-cohort tests fail.

### E1. Same-IR policy funnel across every substrate (provider-free) — M5

- **Question.** Where do grounding, the effect barrier and the exact bound change a compile decision, and do the candidates they refuse replay wrongly on held-out traces?
- **Policies.**
  1. GAC.
  2. Support-only (α=1).
  3. Recurrence-only (grounding off; ungroundable slot bound to the modal training literal).
  4. Effect-barrier-off: declared non-read tools treated as read. Run in replay only, never live.
  5. Stats-only.

  These are the existing funnel policies plus 4.
- **Substrates.**
  - BIRD standard design, 5 dev databases plus train databases;
  - BIRD schema-first;
  - NESTFUL, API-Bank and BFCL v4 (including the writing getter);
  - AppWorld gold and released runs;
  - the 13 GitHub cohorts already done.
  - τ-bench prefix traces if the IR adapter exists.
- **Measurements, per substrate × policy:**
  - candidates admitted;
  - replay pass / abstain / **wrong** on held-out traces;
  - effect-violating executions (replay only);
  - removed requests.
- **Expected evidence.** One table. [HYPOTHESIS] BIRD standard design and BFCL are the substrates most likely to show divergence with wrong replays. NESTFUL may show none, because its replay was 0 wrong under GAC.
- **Data and splits.** The retained splits from each substrate's original protocol. No new data.
- **Statistics.** Counts with exact binomial CIs on the replay-wrong rate per admitted candidate.

### E2. Live forced run of divergent candidates (sealed, small spend) — M5

- **Question.** When a simpler policy admits a candidate that GAC refuses, does deploying it hurt final task quality or cost?
- **Design.**
  - Take the divergent candidates from E1. The leading one, if E1 confirms it, is a recurrence-only BIRD standard-design program that binds a modal table set.
  - Pair three arms on fresh or sealed held-out questions:
    1. unchanged agent;
    2. GAC (which retires, so it equals the unchanged agent, plus its abstention cost);
    3. forced simpler-policy program, run in a read-only sandbox.
  - Use a balanced condition order, recorded and actually rotated, unlike the BIRD original.
- **Sample size.** Fix n from the power table before sealing. 150 pairs detect a comparator miss rate of about 5% at 80% power when the reference arm is clean. Use all remaining sealed BIRD dev questions for the selected databases if fewer are available, and state the power.
- **Metrics.**
  - execution accuracy;
  - compiled-only failures (McNemar);
  - requests, tokens, latency and USD;
  - extra repair calls the agent makes after a wrong prefix.
- **Gate.** Reporting either direction is acceptable. A null result triggers the claim narrowing at G2.
- **Cost.** Under USD 20; BIRD per-episode costs in the retained study were small.

### E3. Validity, power and shift of the admission rule (provider-free) — M6, S3, S4

- **Data.** End-to-end labels from:
  - the 11-repository unfiltered study (3,560 groups, with paired b/c outcomes);
  - the 760-group registered stage;
  - the 132-group time-forward cohort.

  Creation dates and author keys are retained.
- **Rules compared.**
  - naive (empirical rate ≤ α);
  - support floor only;
  - exact one-sided bound at δ (single rule);
  - registered grid.
- **Losses.** Absolute final-contract failure, and paired excess loss (S3).
- **Splits.**
  - **Time-ordered:** calibrate on earlier PRs, test on later ones within each repository.
  - **Leave-one-repository-out:** calibrate on one repository, deploy to another.
  - **Random within-repository** resampling (R=1,000 per cell), as a sanity check only.
- **Grid.**
  - α ∈ {0.01, 0.02, 0.03, 0.05};
  - n ∈ {45, 59, 92, 150, 200, 400} where available.

  Per-repository true rates span 0–4.25%, so α in 0.01–0.03 makes some repositories straddle the target. That is what makes the experiment informative.
- **Outputs.**
  - certificate-failure rate (admitted while test rate > α) per rule, against δ;
  - admission rate (power) per rule;
  - realized test violation among admitted cases.
- **Expected evidence.**
  - [HYPOTHESIS] The naive rule exceeds δ in certificate failures at small n and low α; the exact rule stays at or below δ under random splits.
  - [UNKNOWN] Behaviour under time-ordered and cross-repository splits. That is the scientific content, and a failure there is a finding about the i.i.d. assumption.
- **Caveat to state.** This is a finite-population resampling study of retained labels, not new sampling. It measures behaviour under realistic shift; it does not prove validity.

### E4. Non-compiling efficiency baseline (sealed, small spend) — M7

- **Arms.**
  - unchanged ReAct-style agent;
  - **one-shot planner**: an LLMCompiler/ReWOO-style agent that emits all opening reads in one request, then answers;
  - optionally a **CodeAct-style** arm in which one model request writes code that calls the read tools;
  - GAC compiled program;
  - hand-written program.
- **Workloads.**
  - the three GitHub families, on fresh or post-cutoff records not used in any retained cohort (check availability first; the pools are partly exhausted; post-cutoff pools of 811 PRs and 277 issues exist);
  - BIRD schema-first on 150 sealed questions if any remain unexposed. Otherwise use train databases and label them as development.
- **n.** 100–150 records per family, fixed before sealing from the power table.
- **Metrics.** Exact contract, requests, tokens, latency, USD; paired McNemar and bootstrap CIs; planner plan-validity rate.
- **Interpretation rule, fixed in advance:**
  - If the planner matches GAC's accuracy at at most 1 extra request, the efficiency claim becomes "zero model requests for the opening, plus a certificate"; the request-count advantage is not the headline.
  - If the planner loses accuracy or uses more requests, report the gap.
- **Cost.** Under USD 20.

### Evaluation protocol summary

| Requirement | Specification |
|---|---|
| Datasets and splits | Every number labelled development, sealed held-out, or fresh/post-cutoff. Discovery, train, dev, calibration and test disjoint at the record and author level. Calibration sampled before outcome filtering. |
| Baselines | Unchanged agent; hand-written program; recurrence-only and support-only compilers (same IR); one-shot planner (and CodeAct-style if feasible); adapted AWM as an accuracy-reuse comparator. |
| Ablations | Without witness, without effect barrier (replay only), without bound (support floor), without position invariant (retained suffix-dispatch pilot); calibration-size ablation (E3). |
| Sensitivity | α grid, n grid, independence unit (author/day/week), time-ordered and cross-repository splits, second model where retained. |
| Statistics | Paired exact McNemar; paired bootstrap CIs on differences; exact binomial bounds with stated δ and multiplicity; noninferiority only with a pre-declared margin; power stated beside every null. |
| Error analysis | Violation taxonomy; refusal-stage taxonomy; feasibility-frontier figure. |
| Reproducibility | Sealed protocols; raw outputs; deterministic table regeneration; anonymized artifact frozen at the deadline. |

---

## 9. Proposed paper positioning

### 9.1 Revised central claim

> Recurring read-only openings of tool-using agents can be replaced by deterministic programs that are discovered automatically from traces and admitted only under an exact finite-sample bound on substitution risk. On real GitHub workflows across eleven repositories and on BIRD, the admitted programs match hand-written ones in accuracy and cost (59–74% lower cost than the unchanged agent). The certificate holds end to end on unfiltered, time-forward populations. The binding constraint on certified substitution is the number of independent groups, not program synthesis: most public agent-trace benchmarks cannot support a 5% certificate at all.

**Conditional clause.** Add only if E1/E2 show it:

> …and simpler trace compilers that omit argument grounding admit programs that [measured harm].

If E1/E2 are null, use instead:

> …grounding and the bound changed few decisions on these workloads; their role is to make risk explicit and auditable, not to improve accuracy.

### 9.2 Proposed contribution statement (three items)

1. **Certified substitution.** A compile-or-refuse criterion for replacing an agent's recurring read-only opening with a program. It requires:
   - every argument grounded by a provenance witness;
   - every tool effect declared read-only;
   - the program to start at the first step;
   - an exact one-sided binomial bound on the post-admission violation rate, stated for absolute and excess loss.
2. **Evidence on real workflows.**
   - Paired live-provider studies, including an unfiltered, author-sampled, end-to-end certification across 11 repositories (3,560 groups) and a time-forward cohort.
   - The compiled agent matches hand-written programs at 59–74% lower cost.
   - It is compared against a one-shot planner (E4) and simpler compilers (E1/E2).
3. **The certification frontier.** What certification costs and where it is possible:
   - the support floor as a function of α, δ and the number of candidates;
   - validity and power under time-ordered and cross-repository shift (E3);
   - measured refusals on NESTFUL, API-Bank, BFCL and AppWorld, with the reason for each.

### 9.3 Novelty sentence for the introduction

> Recent agent compilers (Agent JIT, EvoC2F, ToolPro, TraceCompiler) admit compiled plans through tests, contracts or support floors. To our knowledge, none states a finite-sample bound on the violation rate after admission or requires every compiled argument to have a provenance witness. GAC does both, and we measure what that costs in independent data.

Re-verify this sentence against each paper (M4) before use.

### 9.4 Eight-page outline (target page budget)

1. **Introduction (1.0 p).**
   - Problem: decisions at every tool boundary; why recurrence ≠ permission.
   - One-sentence task context, then the issue #4420 example.
   - The three contributions and the headline numbers: at most 6 in the abstract.
2. **Problem and method (2.0 p).**
   - Setting and the three obligations: grounding, effects, risk.
   - Pipeline figure.
   - Admission rule with Proposition 1 (single rule; grid in the appendix).
   - Absolute and excess loss.
   - Power and floor statement.
3. **Experimental design (1.0 p).**
   - Workloads table with development/held-out/fresh labels.
   - Arms, including planner and simpler compilers.
   - Metrics, statistics, and pre-registration practice.
4. **Results (3.0 p).**
   - (a) Headline table: GitHub families and BIRD × arms.
   - (b) End-to-end certificates: 11 repositories plus time-forward, retirements included.
   - (c) What the guards and bound do: E1/E2 table and the E3 validity/power figure.
   - (d) Certification frontier: refusal funnel and feasibility figure.
5. **Related work (0.5 p).** Design-property table (compact).
6. **Limitations (0.5 p).**
   - read-only initial prefixes only;
   - i.i.d. and independence-unit assumption;
   - snapshot-scoped savings;
   - no adaptive workload;
   - a learned gate is not claimed;
   - drift verifiers are null.

After the body: Impact Statement and AI Disclosure (not counted), references, appendix (proof, algorithms, full configuration, every study's detail, claims index).

### 9.5 Uncertainties the positioning cannot remove (state them, don't hide them)

- **Certification-volume tension.** Certifying at α=0.05 needs 92 or more independent groups per family. Families that frequent are exactly those an engineer is most likely to hand-write. GAC's automation value is therefore largest where certification is hardest. Say so, and argue the contribution is making this trade-off explicit and measurable.
- **Scope.** Initial read-only prefixes. The census shows where interior reuse might exist (τ-bench: one pattern, support 96), but nothing is compiled there.

---

## 10. Milestone timeline and decision gates

Today is 2026-12-02. There are about 7 weeks to the 2027-01-22 deadline, including the holiday period (Dec 24–Jan 1, assumed reduced capacity).

| Week | Dates | Milestones | Gate |
|---|---|---|---|
| W0 | Dec 2–8 | Freeze this plan. Draft and **seal** the E1–E4 protocols (git commit before data). Start the reference audit (M8) and the related-work pass (M4). Check fresh-record availability for E4. | — |
| W1 | Dec 9–15 | Run E1 and E3 (provider-free). Write up S3/S4 computations. Check the ICML Dec 15 process update. | **G1 (Dec 15)** |
| — | Dec 16 | ICLR 2027 decision. | **G0 (Dec 16)** |
| W2 | Dec 16–22 | Run E2 and E4 (sealed live). Analyse. Fix the central claim. | **G2 (Dec 22)** |
| W3–W4 | Dec 23–Jan 5 | Port to ICML 2027 style; write the 8-page draft v1 (M2, M3, M9); reorganize the appendix; reproducibility package (S8). | — |
| W5 | Jan 6–12 | Two mock reviews (S9), including a page-1-only "first-stage AC" read. Revise. Anonymized artifact built and frozen. Reciprocal reviewer confirmed. | **G3 (Jan 12)** |
| — | Jan 14 | **Abstract registration** (title, abstract, final author list, contribution type General). | — |
| W6 | Jan 15–21 | Final polish; compliance checks (anonymity, page count, fonts, references, AI disclosure, impact statement). Upload by Jan 21 to keep one day of buffer. | **G4 (Jan 20)** |
| — | Jan 22 AoE | Full paper deadline (supplementary material on the same deadline). | — |

### Decision gates

- **G0 — ICLR status (Dec 16).**
  - **Accept:** stop the ICML plan.
  - **Reject:** proceed.
  - **No decision or delay:** the author decides whether to withdraw from ICLR before Jan 22. This plan cannot proceed to submission while ICLR review is open.
- **G1 — provider-free evidence (Dec 15).** E1 and E3 are complete.
  - If E1 shows **no** divergent candidate on any substrate, E2 cannot run. Proceed with E4 only, and pre-commit to the narrowed claim (§9.1, null variant).
  - If E3 shows the exact rule failing under the time-ordered or cross-repository split, that becomes a stated limitation and a finding. It does not block submission.
- **G2 — claim selection (Dec 22).** Choose one of the outcomes below.

  | Outcome | Condition | Action |
  |---|---|---|
  | **A: strong** | E1/E2 show harm from a simpler policy that GAC prevents, **or** E3 shows naive rules failing where the exact rule holds; **and** E4 does not erase GAC's savings | Submit as General with the full claim |
  | **B: narrowed** | One of the above holds, **or** E4 favours GAC on accuracy or requests | Submit as General with the narrowed claim (risk accounting plus the certification frontier). Risk remains high on significance |
  | **C: insufficient** | E1/E2 null **and** E3 uninformative **and** E4 matches GAC's savings at equal accuracy | **Do not submit to ICML 2027 as General.** Options for the author: (i) a TMLR submission, which judges correctness and evidence rather than significance; (ii) defer to a later venue with an adaptive workload (U1); (iii) rewrite as a Negative Results paper only if the authors can argue a widely held assumption is overturned. The bar is high, and it would be a different paper |

- **G3 — draft quality (Jan 12).**
  - Both mock reviewers can state the contribution from page 1.
  - No main claim depends on an appendix.
  - The body is at most 8 pages.
  - Every §5.5 ledger row is resolved.

  If this fails, use the remaining week for rewriting only, with no new experiments.
- **G4 — compliance (Jan 20).** All M1/M8 checks pass. If any fails, fix it before upload. **Never submit with an unresolved dual-submission or anonymity issue.**

### What "competitive" would require (no promise of acceptance)

- At least one controlled result where the paper's distinctive mechanism changes an outcome that matters (E1/E2 or E3).
- A baseline set that a 2026-aware reviewer accepts as complete (E4 plus simpler compilers).
- Novelty stated against the right prior work (M4).
- An 8-page paper whose first page carries one defensible claim (M2).

**Risks the plan reduces:** desk rejection (K7–K9), presentation (K6, K14, K15), soundness and statistics (K10–K13), baselines (K4), novelty positioning (K5).

**Risks that remain:** significance on simple, homogeneous workflows (K2, K3), read-only scope (K18), and the outcome of E1/E2 (K1). These are judgments about the method's reach, which no rewrite can settle.

---

## 11. Sources and citations

### ICML 2027 official guidance (fetched 2026-12-02)

- Contribution Types: https://icml.cc/Conferences/2027/ContributionTypes
- Call for Papers (8 pages; contribution types; two-stage review; AI disclosure; dual submission; preprints): https://icml.cc/Conferences/2027/CallForPapers
- Dates (abstract Jan 14, full paper Jan 22, first-stage rejections Feb 23, notification May 3): https://icml.cc/Conferences/2027/Dates
- Author Instructions (8-page body, appendices not required reading, no revised PDF during response, anonymous code, AI statement): https://icml.cc/Conferences/2027/AuthorInstructions
- Example paper / style: https://media.icml.cc/Conferences/ICML2027/styles/example_paper.pdf ; https://media.icml.cc/Conferences/ICML2027/styles/icml2027.zip
- Generative AI policy for authors: https://icml.cc/Conferences/2027/UseOfGenerativeAIByAuthors
- LLM policy for reviewers: https://icml.cc/Conferences/2027/LLM-Policy
- Reviewer instructions (tentative discussion window Apr 7–13, 2027): https://icml.cc/Conferences/2027/ReviewerInstructions
- Reciprocal reviewing and quotas: https://icml.cc/Conferences/2027/ReciprocalReviewingAndSubmissionQuotas
- Position-paper call: https://icml.cc/Conferences/2027/CallForPositionPapers
- Peer-review ethics (desk-reject grounds, including hallucinated references): https://icml.cc/Conferences/2027/PeerReviewEthics
- ICML blog, new policies (2026-11-24): https://blog.icml.cc/2026/11/24/new-peer-review-policies-for-icml-2027/
- 2026 Peer Review FAQ (used **only** for the dual-submission precedent, because the 2027 FAQ is a placeholder): https://icml.cc/Conferences/2026/PeerReviewFAQ

### Accepted ICML papers (PMLR)

| Paper | URL |
|---|---|
| Agent JIT Compilation (2026) | https://proceedings.mlr.press/v306/winston26b.html |
| EvoC2F (2026) | https://proceedings.mlr.press/v306/wei26q.html |
| ToolPro / Tool Programs as an Interface (2026) | https://proceedings.mlr.press/v306/liu26cb.html |
| Tvcache (2026) | https://proceedings.mlr.press/v306/kumar26d.html |
| De-Linearizing Agent Traces (2026) | https://proceedings.mlr.press/v306/li26x.html |
| Lifting Traces to Logic / NSI (2026) | https://proceedings.mlr.press/v306/shao26i.html |
| Executable Agentic Memory for GUI Agent (2026) | https://proceedings.mlr.press/v306/qin26m.html |
| Anytime Safe PAC Efficient Reasoning (2026) | https://proceedings.mlr.press/v306/yu26bm.html |
| Conformal Thinking (2026) | https://proceedings.mlr.press/v306/wang26hd.html |
| RACER (2026) | https://proceedings.mlr.press/v306/hao26c.html |
| Conformal Policy Control (2026, spotlight) | https://proceedings.mlr.press/v306/prinster26a.html |
| Towards a Science of AI Agent Reliability (2026) | https://proceedings.mlr.press/v306/rabanser26a.html |
| Position: Preregister Experiments with AI Agents (2026) | https://proceedings.mlr.press/v306/vaccaro26a.html |
| Agent Workflow Memory (2025) | https://proceedings.mlr.press/v267/wang25bx.html |
| A Unified Approach to Routing and Cascading for LLMs (2025) | https://proceedings.mlr.press/v267/dekoninck25a.html |
| FactTest (2025) | https://proceedings.mlr.press/v267/nie25a.html |
| BFCL (2025) | https://proceedings.mlr.press/v267/patil25a.html |
| Position: Scaling LLM Agents Requires Asymptotic Analysis (2025) | https://proceedings.mlr.press/v267/meyerson25a.html |
| Prune 'n Predict (2025) | https://proceedings.mlr.press/v267/vishwakarma25b.html |
| LLMCompiler (2024) | https://proceedings.mlr.press/v235/kim24y.html |
| CodeAct (2024) | https://proceedings.mlr.press/v235/wang24h.html |
| TroVE (2024) | https://proceedings.mlr.press/v235/wang24az.html |
| Conformal Factuality Guarantees (2024) | https://proceedings.mlr.press/v235/mohri24a.html |
| TravelPlanner (2024, spotlight) | https://proceedings.mlr.press/v235/xie24j.html |

### Not ICML (cite at the venue found)

- ASI: COLM 2025, https://arxiv.org/abs/2504.06821
- Agentic Plan Caching: NeurIPS 2025, https://neurips.cc/virtual/2025/poster/116166
- Learn-by-interact: ICLR 2025
- AFlow: ICLR 2025
- Trace: NeurIPS 2024
- GEPA: ICLR 2026
- RouteLLM: ICLR 2025
- AI Agents That Matter: TMLR 2025

### Repository sources used

- `paper/iclr/main.tex`, `paper/iclr/sections/*.tex`, `paper/iclr/appendix.tex`, `paper/iclr/tables/*.tex`
- `paper/iclr/README.md`, `paper/iclr/upload/README.md`
- `paper/reviews/ICLR-{1,2,3}.txt`, `paper/reviews/Ans-general.txt`, `paper/reviews/ICLR_2027_Reviewer_Feedback_Final_Report_2026-11-06.md`
- `gac-expansion.md` (§0, §9–§11, §16), `paper/supplementary/expansion-evidence-synthesis.md`
- `paper/README.md`; `.github/pull_request_template.md`

---

## 12. Explicit assumptions and limitations of this plan

1. **Policy facts are as of 2026-12-02.**
   - ICML has announced submission-process updates "by December 15".
   - The 2027 Peer Review FAQ was a placeholder; the 2026 FAQ was used only for dual-submission precedent.
   - Whether the contribution type can be changed after submission was **not found**.
   - The type-specific review forms are not yet published.
   - ICML sources conflict on file size (50 MB vs 10 MB); assume the smaller.
2. **ICLR timing is assumed** from the repository's notes: decision 2026-12-16. ICLR's handling of rejected-paper anonymity was not checked.
3. **The accepted-paper analysis is based on paper content, not reviews**, because OpenReview blocked automated access.
   - "Evidence important for acceptance" is inferred.
   - RACER and the position papers were read at the abstract level.
   - No acceptance is attributed to any single technique.
4. **No numbers were re-derived** for this plan. Values are quoted from the manuscript and retained summaries, which have their own audit (`paper/reviews/audit.md`).
5. **About 40 appendix pages and the individual protocols were skimmed, not read line by line.** Findings about them rest on the main text, the appendix sections listed in §2.2, and the repository's syntheses.
6. **Effort and cost estimates** are judgments for one experienced maintainer, using the per-episode costs of the retained studies. Fresh-record availability for E4 and E2 must be checked before sealing; earlier pools were exhausted.
7. **Experimental outcomes marked [HYPOTHESIS] may not occur.** The decision gates exist so that a null or adverse result changes the claim rather than being hidden.
8. **This plan does not and cannot estimate acceptance probability.** It identifies which risks can be reduced before 2027-01-22 and which depend on how reviewers judge the significance of read-only prefix compilation on homogeneous workflows.
