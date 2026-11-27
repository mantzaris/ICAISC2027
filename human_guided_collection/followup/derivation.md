# Influence-weighted predictive verification

Fix the observations, current report factors and candidate measurement. For a
report group g, let P be the full model and Q the model with only g's current
factor deleted. Introduce an auxiliary fair binary model selector M. Under the
constructed mixture, P(Y|M=1)=P(Y) and P(Y|M=0)=Q(Y). Then

\[
 I(M;Y)=H((P(Y)+Q(Y))/2)-[H(P(Y))+H(Q(Y))]/2
       =\operatorname{JS}(P(Y),Q(Y)).
\]

This is the information a candidate measurement provides about which of the two
report models generated it. It is distinct from the first study's change in
equally weighted target disagreement after conditioning. The selector here is an
interpretive construction; its fair prior is not a claim that the report is
correct with probability one half.

For a binary target, write u=P(Z=1), v=Q(Z=1). Squared-loss Bayes actions are these
probabilities. Their between-model variance is (u-v)^2/4. Therefore the new term
can be written as four times that decision-influence variance multiplied by
information about the report model:

\[
 V_g(a)=4\operatorname{Var}_M\{E[Z\mid M]\}\,I(M;Y_a)
       =(u-v)^2\operatorname{JS}(P(Y_a),Q(Y_a)).
\]

The actual acquisition adds the validity/reliability weighted average of V to
target information gain. This is a proposed weighting of established quantities,
not a new mutual-information identity or a claim of globally optimal design.

**Proposition.** For binary observations and nonnegative weights omega_g, let
V=sum_g omega_g V_g / max(1,sum_g omega_g). Then 0 <= V <= 1. It is zero if every
positive-weight group has either u=v or identical predictive observation
distributions. With lambda >= 0, I(Z;Y) <= S_IPV <= I(Z;Y)+lambda <= 1+lambda.

**Proof.** A squared difference between probabilities lies in [0,1]. Binary
Jensen--Shannon divergence lies in [0,1] bits and vanishes for equal
distributions. Their product inherits those bounds and zero cases. The
normalization makes the sum a subconvex combination. Binary target mutual
information is also at most one bit. These facts give the stated inequalities.

The zero cases exclude target-irrelevant report disputes and uninformative
verification channels. They do not guarantee a positive true-outcome utility:
both models can be wrong, a useful measurement may reveal disagreement, and a
large coefficient can waste scarce collection on resolving a report instead of
the task. The selected coefficient and the no-influence predictive-JS comparator
test this tradeoff empirically.

The Brier acquisition control uses a separate exact one-step identity under the
current model:

\[
 B(a)=\operatorname{Var}(E[Z\mid Y_a])
     =\sum_y p(y\mid a)(p(Z=1\mid y,a)-p(Z=1))^2.
\]

This is the reduction in Bayes Brier risk by the law of total variance. Comparing
IPV with it checks whether any advantage over entropy EIG merely reflects the
evaluation's squared-loss objective.
