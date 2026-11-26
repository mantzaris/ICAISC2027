# Follow-up evaluation protocol

This is a distinct follow-up designed after the first study. Exact hashes, timestamps, and tasks are frozen in `protocol.json` only after development checks finish and before any follow-up evaluation run exists. The first study's implementation remains unchanged.

The two proposals are paced evidence retention and generative temporal explanations. The final design uses the same frozen Qwen3-8B model, generation cadence, decoding settings, raw observation interface, and simulated budgets as their concurrent references. On real records, every method shares the same chronological calibration and generative probability adapter. No weights are trained. The temporal method expands generated state/cause weights into explicit time-indexed hypotheses, including two-source faults; its family is a scaffold, not unconstrained model discovery.

## Independent evaluation units

- Synthetic primary: 96 fresh worlds per regime, four regimes, six methods (2,304 episodes). References include feedback BED, temporal BED, soft BED without age discounting, and fixed probing.
- Components: twelve fresh worlds per regime and eight method variants (384 episodes). Tests remove pacing, retention, generated proposal weights, multiple-fault support, or temporal segmentation.
- Synthetic stress: five conditions, six fresh worlds per regime, four core methods (480 episodes). Conditions are half sensing budgets, 20% missingness, dependent verification, two-source faults, and five repeated exposures. Stress findings are exploratory.
- Real: 89 nonoverlapping held-out windows from five later recording dates, four core methods, and three separately reported conditions (1,068 episodes): native measurements, injected gradual drift, and injected reversals. The latter two are semi-synthetic.

The planned total is 4,236 evaluation episodes, 286,464 decisions, and 71,616 rollout generations. Development and smoke episodes are separate. The original and follow-up evaluation worlds are disjoint; real calibration/development/test dates are disjoint. No test label selects a window or enters a policy prompt.

## Prespecified interpretation

The original first-24-post-event Brier endpoint remains visible. To address late failures, add mean Brier over post-event epochs 24--35. Four new-method/reference pairs across these two endpoints give eight contrasts, using paired world bootstraps with two-sided 99.375% intervals. Synthetic success requires both endpoints to improve against both references, at least 10% point improvement in the first endpoint, and all stable/genuine-change guards to pass. The eight guards use an upper 99.375% bound below +0.02 as a separately corrected family. Final sustained recovery remains a descriptive secondary endpoint.

The real primary endpoint is Brier over epochs 16--63, averaging windows within each recording date and then giving dates equal weight. Four contrasts use paired resampling of the five dates and two-sided 98.75% intervals. Native-real success requires both reference comparisons to improve. Windows and timesteps are not treated as independent rooms. Window-level and contiguous-block analyses are descriptive sensitivities. Joint success requires both synthetic and native-real success; semi-synthetic performance cannot substitute for success on native recordings.

Bootstrap reductions and sign-flip summaries run on CUDA. Sign flips are secondary and assume symmetric paired differences. Exploratory component and stress intervals are 95%. All invalid responses, waits, and exhausted budgets remain included. Full decision replay uses recorded generations rather than promising identical fresh LLM sampling. The numerical trace tolerance is 1e-5 absolute, fixed after checking development FP32 reduction roundoff; actions and prompt checksums must match exactly. Verified original committed forecast decimals populate subsequent replay history.

Both proposed approaches, their controls, and unsuccessful outcomes remain reported. No evaluation-driven tuning, seed extension, endpoint switching, or selective removal of failures is allowed. A successful approach enters the main paper as a clearly identified follow-up comparison; any unsuccessful approach remains visible in the accompanying results.
