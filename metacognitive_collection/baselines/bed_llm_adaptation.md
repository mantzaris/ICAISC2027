# BED-LLM adaptation and comparison contract

Reference: Choudhury et al., *BED-LLM: Intelligent Information Gathering with LLMs and Bayesian Experimental Design*, arXiv:2508.21184v3. The official MIT source snapshot in `upstream/` is pinned to commit `476d6df917d7b91ad8869667192b06a2e0f22b80`. Only `utils.py`, `concept_sampler.py`, and the license are vendored; they are unmodified. The adaptation is implemented independently in `../src/baseline.py` and `../src/acquisition.py`.

The baseline is a finite-hypothesis **domain adaptation**, not a reproduction of the authors' benchmark scores. It shares the local frozen Qwen3-8B backbone, source descriptions, raw received history, action menu, and separate resource feasibility mask with the proposed method.

| Component | Published approach / pinned implementation | Sensor adaptation |
| --- | --- | --- |
| Hypothesis construction | Joint generation of diverse candidates; previous valid candidates can be retained. | Joint generation of 14 typed state/explanation weights and a revised explanation. Positive-weight slots form the candidate set; duplicate samples are unnecessary in this small ontology. This limits open-ended discovery for every arm. |
| Prior | Uniform mass over retained hypotheses. | Same uniformization for `bed` and `bed_cost`; generated magnitudes are discarded after candidate construction. |
| Candidate actions | Generated questions. | Exhaustively enumerate four sensor requests; unavailable, duplicate, or unaffordable samples are masked. |
| Likelihood | Nondeterministic LLM answer probabilities; no deterministic-entropy shortcut. | Shared LLM-elicited outcome table indexed by source, state, cause, and sample age. The primary interface is selected during development and recorded in preregistration. |
| Compatibility | Optional log-probability filter rejects if contradictory-answer probability exceeds a threshold; every history pair must pass. Default upstream rejection threshold is 0.3. | Retain a candidate only if every received nonmissing outcome has probability at least the declared acceptance threshold. Acceptance threshold `tau` corresponds to upstream rejection threshold `1-tau`. Sensor noise requires development calibration of this choice. |
| Time | Question history about a largely static target. | Acquisition age and one-epoch response lag are explicit. Hypotheses describe stable state, recent world change, recent single-source fault, or unresolved behavior. Historical samples use age-binned likelihoods. |
| Memory | Conversation history; no proposed error ledger. | Same raw history as the other arms, without an explicit error summary. All raw forecasts remain available. |
| Acquisition | Full EIG: entropy of predictive mixture minus expected conditional entropy. | Same expression; `bed` ranks by joint EIG. `bed_cost` divides by the exact resource denominator used by the proposed method. Information is in nats; upstream helpers use bits, so comparisons convert units. |
| Empty pool | Upstream has generation/retry and fallback machinery; behavior depends on configuration. | Explicit conservative state mixture over the unresolved explanation, recorded as `empty_filter=true`. No hidden truth, answer-mode switch, or unlogged retry. |
| Inference accounting | Multiple hypothesis/answer calls. | The finite shared likelihood table is generated once and cached; episode generation still occurs every epoch. Report setup separately from batched episode cost. |

The `bed_soft` sensitivity comparator uses the same generated candidate set but replaces hard compatibility with a normalized product of received-outcome likelihoods. It is an independently specified stronger check, not a method claimed by the BED-LLM authors. Its scores use the same resource denominator. It also exposes a limitation: repeated evidence and misspecified time models can make a likelihood product overconfident.

Mechanism comparisons do not depend on the external baseline being weak. `attributed` and `proposed` share belief generation, probability interface, evidence retention, feasibility, and the resource denominator; only the diagnostic-information weight differs. `aggregate` versus `attributed` holds acquisition fixed. `prose` presents the same feedback facts in sentences, inspired by Reflexion without claiming to reproduce that full system.

## Verification

Before evaluation, compare CUDA information gains and selected actions against the pinned upstream EIG helpers on identical probability tables, including noisy uninformative and deterministic informative cases. A native animal-question smoke check must exercise local generation and filtering; its limited scope is recorded with the result. Unsupported probability extraction fails explicitly. The source license and hashes accompany the comparison artifacts.

Any remaining differences, including unsuccessful calibration, empty pools, or inferior baseline performance, must be reported rather than attributed to the original authors' implementation.
