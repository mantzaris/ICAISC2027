# Operator attention, visual distraction and fatigue

This is an editorial revision and a **future validation design**, added after
the completed studies on November 27, 2026. It is not a new preregistration or
a new experiment. The original five-target primary family remains unchanged;
four targets passed and the joint claim failed.

On November 28, a further user request authorized an
[exploratory analysis of saved traces](../attention_metrics/README.md).
It now measures scheduled report text, mode changes, rejected and misleading
report exposures, duplicate-source acquisitions, terminal contribution
diagnostics, forecast movement and executed operations, alongside review count.
This addition is separate from the original 28-hour window, which remains closed.
It supplies evidence about simulated attention demands, not human fatigue or
display clutter. The original three studies and their archives remain unchanged.

A subsequent request adds a separate
[conditional computational fatigue-load model](../fatigue_model/README.md).
Its unit linear scenario produces 28.0% lower accumulated proxy load than
always-review and 9.8% lower than fixed-one. Convex effort removes the latter
advantage, and expensive rejection handling reverses it. The figure and complete
cost grid show these conditions explicitly. This is an uncalibrated scenario
model, not a participant measurement or an update to the earlier frozen plan.

## The intended contribution

Use the paper to ask: **Can decision-guided review reduce the material an
operator needs to inspect while preserving decision quality and important cues?**

The completed computational evidence supports fewer charged report reviews
against reviewing both reports. It does not measure screen clutter, actual
interruptions, human workload, fatigue, eye movements or reading time.
The 57.3% saving must not be described as 57.3% less cognitive fatigue.

The existing full graph/list workbench supports cited edits, previews and
overrides. It has not been replaced with an experimentally validated focused
display. The large network figures are full audit views, not evidence of
visual simplicity. The three science archives remain immutable; current
manuscript changes are a separately recorded editorial revision.

## Define spurious carefully

Distinguish false information, repeated provenance, low expected decision value,
expired information and unavailable actions. These are different categories.

A correct report can be unhelpful now. Contradictory evidence can be important.
A low model score is not proof of irrelevance; an unread report's true usefulness
is not available to the live selector. The copied-source verifier failure in the
completed study shows why automatic rejection itself requires scrutiny.

A proposed focused view would:

- Prioritize decision-relevant options, sources and report topics.
- Group proven common-provenance duplicates with counts and reversible expansion.
- Retain visible uncertainty, source limitations and counterevidence.
- Keep node positions stable and synchronize graph/list selection.
- Explain deferred emphasis, show the count of deferred items, and offer a
  one-action full-view override.
- Preserve all original evidence and rejected interpretations in the audit trail.

These are design requirements for a later implementation, not claims that the
current interface already performs or benefits from this filtering.

## Separate the four outcomes

| Construct | Suitable observation | Current evidence |
| --- | --- | --- |
| Potential review demand | Review requests, scheduled text and trace diagnostics | Original counts plus exploratory saved-trace analysis |
| Visual exposure/clutter | Displayed items, duplication, occlusion, perceptual search measures | Not measured |
| Experienced workload | Human subjective workload and task-performance measures | Not measured |
| Cognitive fatigue | Change over sustained task blocks on a separately chosen fatigue measure | Not measured |

[NASA-TLX](https://www.nasa.gov/human-systems-integration-division/nasa-task-load-index-tlx/)
assesses subjective workload, not fatigue itself.
[Rosenholtz, Li and Nakano (2007)](https://doi.org/10.1167/7.2.17) provide
perceptual clutter measures; graph node count alone is not a substitute.
[Van der Linden, Frese and Meijman (2003)](https://doi.org/10.1016/S0001-6918(02)00150-6)
study fatigue after sustained demanding work, unlike a four-tick simulation.
[Iqbal and Horvitz (2010)](https://www.microsoft.com/en-us/research/publication/notifications-and-awareness-a-field-study-of-alert-usage-and-preferences/)
show why reduced notification can also induce manual self-checking.

## Falsifiable next evaluation

Use new cases and wording. Fix all display rules on development data.
Compare full versus focused presentation under matched acquisition histories.
Separately compare both-review, fixed-polarity and selective-review schedules,
so the display and scheduling effects can be identified.

A computational selector test should report display exposure and duplication
alongside critical-cue retention and all false deferrals. Use task-generator
criticality labels for synthetic data and independent relevance assessment for
native reports; do not use hidden labels to construct the live display.
Agent substitutes can test retrieval, decisions and exposure counts. They cannot
produce evidence of human fatigue.

A participant study should counterbalance tasks and presentation order, match
available facts and scenario difficulty, and model participant/task effects.
Measure actual review/search time, reveals, repeated self-checking, accuracy,
calibration, critical-cue omissions and block-level workload. Add baseline and
repeated fatigue measurement over sustained blocks for a fatigue claim.

The proposed workload hypothesis requires a lower prespecified workload outcome,
noninferior task quality and acceptable critical-cue detection together.
The fatigue hypothesis additionally requires a smaller increase in the selected
fatigue measure over time. Choose the instrument, meaningful-change thresholds,
sample size, block length, error margins and multiplicity rule from external
evidence and a disjoint pilot, then register them before confirmatory collection.
These hypotheses have not been tested here.

## Manuscript language

Supported: “Selective review reduces charged review requests within the tested
model while meeting a declared quality tolerance against reviewing both reports.”

Motivation: “This mechanism could help allocate operator attention and reduce
avoidable inspection.”

Unestablished: “The interface reduces visual clutter,” “operators experience
less fatigue,” “the graph improves comprehension,” or “all filtered material
is spurious.”

The fifth primary target still fails, native predictions equal never-review,
and the fixed-polarity comparator remains competitive. The framing must retain
these facts.
