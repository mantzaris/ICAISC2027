# Development decisions

These entries precede held-out evaluation. Failed development artifacts are retained.

## Runtime and information boundary

The local Qwen3-8B revision is pinned in `runtime/model_manifest.json`; model weights remain frozen. The RTX PRO 4500 runs model inference, potential-outcome generation, acquisition calculations, and statistical reductions. CPU work handles strings, files, orchestration, reference checks, and plotting.

Ten initial CUDA checks passed. They cover full information gain (including conditional entropy), the chain rule, paired worlds, forecast commitment, observation timing, resource caps, monitor limiting cases, evidence citations, and equal raw-history availability. Additional development fixes make action feasibility depend on the declared worst-case delay rather than the unrealized jitter draw. Summaries use the same received observations exposed in raw history, including when missing samples occur.

The first eager-inference benchmark produced four valid outputs in eight trials. Invalid completions repeated whitespace until their token limit. This is an implementation failure, not a research result. Compact constrained JSON and compiled GPU execution are being benchmarked. All subsequent prompts and decoding settings will be frozen before evaluation.

Profiling isolated a second problem to the bounded JSON grammar. Ordinary generation took 2.23 seconds for 1,536 output tokens, while the original schema took over a minute. A simpler structural schema, followed by the same strict value/length/citation validation, reduced a 16-response sampled batch to 1.63 seconds for 1,025 tokens. The prompt now explicitly names the JSON keys and requests a revision under 120 characters; the validator still enforces 14 integer weights in [0,100], positive total mass, a 180-character maximum, and at most three real observation IDs.

Before observing any complete pilot outcomes, the primary architecture was set to two timescales: a new generated belief every four decision epochs, with observation arrivals, committed forecasts, resource checks, and acquisition scores updated every epoch. This models expensive generative reasoning over faster collection streams and makes the study tractable on one GPU. Every arm shares this cadence; BED compatibility filtering can update between generation calls. The period-one sensitivity will test dependence on this choice. This is a prospective refinement of the original every-epoch generation plan, not an outcome-selected optimization.

## Probability interface

The first binary-token likelihood table did not reproduce stated nominal sensor probabilities. For example, a source described as 88% accurate received P(reading=1 | state=1)=0.00091. Both token logits were present; this was a semantic/calibration failure, not missing log probabilities. The original table is retained. Explicit numeric probability elicitation will be assessed against the public nominal sensor description on development data. If adopted, it will be a declared change to the planned primary interface, shared by every method, with token-logit results retained as a calibration diagnostic. No hidden evaluation outcomes will be used to construct the table.

The first numeric prompt also failed a nominal check: it returned accuracy for both state labels. A revised prompt spells out both nominal conditional probabilities and asks specifically for report=1. A semantic smoke test and native animal-question check accompany this revision. Original probability tables are retained under their distinct prompt hashes.

The revised likelihood prompt passed all eight nominal state/source checks. Independent semantic checks returned 4 for 2+2, 156 for 12*13, `tac` for reversed `cat`, and 0.12 for the reversed-state sensor example. The native animal-question smoke check identified elephant in two questions; four CUDA information-gain cases agreed with the pinned upstream helpers to 1e-6 nats.

The first full pilot exposed frequent 13-element vectors when the grammar omitted the exact array length. Those outputs were rejected and produced the declared wait/last-belief fallback. The 14-element constraint is being restored while keeping the slow bounded-string constraint out of the grammar. The failed pilot is retained as development evidence, not pooled with final experiments.

The corrected-length pilot (`dev_pilot_v2`, two worlds per regime) produced usable records but exposed poor direct joint-belief discrimination: many state forecasts stayed near 0.5. The soft-likelihood comparator performed well in stable conditions and poorly after genuine changes. A development-only interface revision asks separately for current-state probability and explanation weights conditional on each state, then constructs the normalized joint distribution as their product. It introduces no training, hidden labels, or method-specific probability interface. Zero-mass conditional rows use a declared uniform conditional distribution. This revision is being evaluated on the same development worlds; pilot results cannot support held-out performance claims.

The factored-interface pilot (`dev_pilot_v3`) produced more discriminating forecasts but revealed acquisition blindness: exact generated point masses made EIG zero and caused long periods without observations. Before the full development grid, a fixed 2% uniform-support mixture was added after belief construction to **every** method. It is applied once to the base belief, not compounded over intervening epochs. The same normalized mixture supplies both forecasts and information scores. BED filtering still acts on generated candidates before this mixture. A zero-floor evaluation sensitivity is required to separate this shared robustness guard from the proposed error gate; it is not claimed as a new mathematical idea.

The final benchmark balances the hidden initial state by seed parity while consuming the old initialization draw to preserve subsequent disturbance streams. Source identity is balanced by seed modulo three. The planned main count is therefore 42 worlds per regime (a multiple of six). Provenance permutations use a separate SHA-256-derived shift rather than the fault-source modulo. Episode scheduling is shuffled with a fixed orchestration seed. These choices are fixed before the full development suite and held-out evaluation.

The v4 development suite was stopped after an audit identified a format artifact: many invalid updates cited four real received observations, exceeding the declared maximum of three. The grammar now enforces the three-item limit directly (without restoring the slow bounded-string rule). This prevents citation-count failures rather than selectively repairing outcomes. All v4 artifacts are retained and excluded from final performance estimates. The v5 suite reruns the same development seeds and integrates the previously specified recency-tempered comparator and fixed-alarm control. No held-out seed was opened.

Recovery reporting was prospectively clarified as retrospective final sustained recovery within a common 36-epoch post-event follow-up: five-epoch mean Brier <=0.1 for three consecutive windows, with no later relapse. Episodes without a post-event excursion receive zero; persistent failures are censored. The primary endpoint remains mean Brier over the first 24 post-event epochs.

The development log inspection also identified an absent optional NVML binding: early telemetry threads failed while numerical experiments continued. Development energy is therefore unavailable and must not be reconstructed from unrelated power readings. Before evaluation, `nvidia-ml-py` is installed and locked, and telemetry initialization is changed to fail synchronously. A measured telemetry smoke check is required before the final study.

## Prior-method scope

The pinned BED-LLM source is revision `476d6df917d7b91ad8869667192b06a2e0f22b80` (MIT). The sensor benchmark changes its action space, hypothesis vocabulary, timing, and noisy-answer filtering. Results will be labeled a domain adaptation. A soft-likelihood update is an additional stronger sensitivity comparator, not attributed to the BED-LLM authors. The main matched fixed-joint arm independently isolates the proposed acquisition equation.

## Diagnostic-dependence implementation

Before any stress runs, the shared disturbance was corrected to reuse the affected routine source's latent corruption draw for D, with the declared mixing probability. D retains its own nominal observation noise. Correlation is indexed by acquisition tick; asynchronous samples need not share the same disturbance. This stress tests a violation of the agent's stated independence model.

## Final feedback extension before evaluation

The v5 suite selected half-life 8, diagnostic weight 1, kappa 0.46351117, compatibility acceptance 0.1, and BED recent half-life 4. Its selected reserve controller had mean gate 0.10001397, nearly the quiet floor, and corrupted-world Brier 0.239 versus 0.111 for BED recent in the earlier grid. These are development results only. The final extension in [feedback_update.md](feedback_update.md) tests direct evidence tempering over the same development split and preserves the original controller as a comparator. This is the last method-design round before evaluation.
