# Prospective method revision after development pilots

No held-out evaluation has started. The initial pilots exposed two operational failures: exact generative point beliefs can make all acquisition gains zero, and greedy collection can spend independent-check capacity before an intervention. The study therefore retains the original equation as `gate_only` and adds an explicitly tested extension as `proposed`. This document supersedes the gate-only implementation detail in the execution plan; the research question, matched controls, and original hypothesis remain.

Let `b_t` be the generated base joint belief (or the adapted baseline's filtered belief), and let `u(z,h)=1/14`. Every arm uses a fixed support floor `epsilon=0.02`. The full method additionally reopens alternative explanations in proportion to the excess-error gate:

```math
\begin{aligned}
v_t &= \frac{g_t-\eta}{1-\eta},\\
\rho_t &= \epsilon+(1-\epsilon)\rho_{\max}v_t,
\qquad \rho_{\max}=0.4,\\
\widetilde b_t &= (1-\rho_t)b_t+\rho_t u,\\
S_t^{\mathrm{reserve}}(a)&=
\frac{I_{\widetilde b_t}(Z;Y_a)+\lambda g_t I_{\widetilde b_t}(H;Y_a\mid Z)}
{1+e_a/R_t^E+b_a/R_t^B+m_a/(R_t^A g_t)+\delta_a/(T-t)}.
\end{aligned}
```

Here `g_t` is exactly the received-error monitor from the execution plan, and hence `v_t` lies in [0,1]. The support mixture and the active-resource price are the new domain-specific extension. At the quiet floor `g=0.1`, active collection incurs ten times its ordinary resource ratio. Unexpected errors relax that reserve and expand the decision distribution's support. Hard resource caps never change. Zero-cost/zero-resource conventions remain as specified in the plan.

The same `b_tilde` produces reported state forecasts, committed sensor forecasts, and all information gains. It is not a calibrated Bayesian posterior or evidence that a particular source is faulty. A genuine change can reopen alternatives in exactly the same way. Mixtures are formed from the base belief each epoch, without repeated compounding. Base beliefs and mixture weights are logged for replay.

`gate_only` uses the original error-weighted numerator, a fixed 2% mixture, and the ordinary denominator. `attributed` uses a fixed joint-information numerator, the same fixed mixture, and the ordinary denominator. The full method's ablations separately remove reopening (`no_reopen`), adaptive reservation (`no_reserve`), conditional diagnostic information (`no_diagnostic`), age decay (`no_age`), and noise centering (`no_centering`). A zero-support-floor sensitivity checks how much the shared guard contributes. A period-one sensitivity tests the two-timescale architecture.

An additional `fixed_alarm` control will hold the control gate at its mean over the selected full-method development run, while retaining the same equations, raw evidence, and attributed ledger. This distinguishes error-dependent timing from simply using a larger constant support mixture or a more conservative constant active-resource price. The value is selected from development records only and frozen before evaluation. The measured residual gate remains available in logs separately from the control gate.

The new components were chosen from identifiable pilot failure mechanisms, not held-out scores. Their fixed defaults are not separately tuned. The predeclared six-setting development grid still varies only diagnostic weight {0.5,1,2} and half-life {4,8}; the nominal development arm supplies the monitor threshold. The BED compatibility acceptance threshold is selected from {0.02,0.1,0.3,0.7}, with the last setting corresponding to the upstream default contradiction-rejection threshold of 0.3. The stronger soft-likelihood comparator remains in evaluation regardless of its performance.

The controlled contribution is the measured effect of error-dependent support and diagnostic reservation in asynchronous generative collection. Uniform mixtures, information gain, active diagnosis, and Bayesian filtering are established ideas. A negative isolated ablation or a failed genuine-change guard will narrow the paper's claims.
