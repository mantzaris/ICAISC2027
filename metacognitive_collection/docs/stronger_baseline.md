# Prospective stronger baseline

The original soft-likelihood sensitivity can retain stale evidence and become confidently wrong after a genuine change. To avoid resting a robustness claim on that weakness, the final comparison will also include `bed_recent`: the same generated candidates, source/age likelihood table, raw-history window, resource denominator, and fixed support floor, with historical log likelihoods discounted by acquisition age.

Its unnormalized weight is

```math
\log w_t(z,h)=\sum_{i\in D_t}2^{-(t-\tau_i)/h_B}\log L_t(y_i\mid z,h,s_i),
```

masked to the generated candidate support and normalized with a GPU softmax. This is a recency-tempered likelihood heuristic, not the published BED-LLM algorithm or a claim to a new Bayesian posterior. It receives neither attributed error summaries nor the proposed error-dependent support mixture or diagnostic reserve. The same fixed 2% support guard is applied after weighting.

The half-life `h_B` is selected from {4,8} on the same 12 development seeds per regime using mean post-event Brier across all four regimes. This decision and comparison were specified before held-out evaluation. The original hard-filter BED variants and the untempered soft variant remain in the main results. The implementation is `src/baseline_recent.py`; integration followed the controlled stop of the v4 development process, so recorded source snapshots cannot describe changed in-memory code.
