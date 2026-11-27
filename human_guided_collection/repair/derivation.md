# Structural compilation and delayed review value

Let Z be a binary target, X the original four-feature snapshot, and θ=(a,f) a candidate alias/polarity edit. Tθ leaves A,C,D unchanged and maps B to (A if a=1 else B) XOR f. Rather than multiplying another independent observation factor into the graph, compile its full joint observation law:

    Pθ(Z=z,S=s) = Σx 1[s=Tθ(x)] P0(Z=z,X=x).                 (R1)

This push-forward is a generic executable edit operation. It preserves dependencies caused by copying: when a=1,f=0, observing A and then B is observing the same feature twice. It also preserves correlations already present in a native calibration distribution. The four candidate edits remain a finite predefined vocabulary; R1 does not discover arbitrary new graph structures.

An exact quotation supports a report interpretation, not its real-world truth. Let Dq be the notice's declared bit and Rq the editor's output (0,1,abstain). The benchmark notice channel P(Dq|θq) has .90 correctness, and Cq(Rq|Dq) is fixed from development. Compose them and maintain a coherent joint mixture:

    P(θ,Z,S,R) = πθ Pθ(Z,S) Πq Σd P(Dq=d|θq) Cq(Rq|d).      (R2)

Only acquired sensor values and requested report outputs condition this law. A rejected/abstaining editor response still consumes its review tick; its modeled probability can carry calibrated information. The selector sees report topic/availability but not unread content. All policies share this same channel and model family.

For belief b and remaining physical budget B, the terminal Bayes risk of the posterior mean forecast under binary Brier loss is r(b)=p_b(1-p_b). With h remaining ticks, define Qh(stop)=r(b); for a feasible acquisition or review a, let

    Qh(a|b,B) = cq 1[a is review] + E_y Jh-1(b^{a,y},B-c_a),
    Jh(b,B) = min_{a ∈ feasible ∪ {stop}} Qh(a|b,B),          (R3)
    J0(b,B) = r(b).

The proposed **downstream structural-review gain** is the application-specific comparison

    Gh(q|b,B) = min_{a ∈ sensors ∪ {stop}} Qh(a|b,B)
               - Qh(q|b,B).                                (R4)

A positive gain means reviewing q now beats every sensing/stopping option now, after accounting for later conditional collection, review price, the consumed tick and physical constraints. Future reviews remain allowed in the continuation values of both terms. Choose the feasible action with minimum Q; deterministic ties prefer stop, then A/B/C/D, then lineage/polarity. In code the strict improvement tolerance is 1e-12. All finite-state masses and Bellman recursions run on CUDA float64.

R3 is standard finite-horizon Bayesian decision planning, and R4 is a value-of-information specialization, **not a claim to invent Bellman recursion or value of information**. The methodological contribution is integrating cited executable dependency edits with a report-query policy whose value depends on later collection, and testing the complete information boundary under matched editor capabilities.

## Why immediate target influence can miss a useful review

Let Z and M be independent fair bits, B=Z XOR M, and a report R reveal M with .90 accuracy. R is independent of Z, so I(Z;R)=0 and review alone leaves target Brier risk at .25. B alone also leaves risk .25. After both R and B, P(Z=B XOR R)=.90, giving Bayes risk .90×.10=.09. Thus the report's downstream risk reduction is .16 despite zero current target information. A report-target influence bonus that vanishes at zero immediate influence cannot express this option value at the initial state. The implemented unit test reproduces all three risks. This is a diagnostic counterexample to a myopic design, not a new information-theoretic identity.

## Scope of optimality

Exact enumeration solves the declared finite joint model and horizon. It does not prove optimality under an incorrectly calibrated native forecast, an unmodeled transformation, inaccurate interpretation-confusion estimates, longer horizons or changed notice reliability. The .55-truth stress expressly breaks the .90 notice assumption. The independence ablation demonstrates why duplicated evidence must not be counted as fresh independent corroboration. Functional annotations and delayed value are computational claims; neither is evidence of superior human decisions.
