# Follow-up figure plan

Five main figures and one supplemental failure case are generated from archived data tables. Numerical summaries and resampling run on CUDA; Matplotlib renders static PDF, SVG, and PNG figures. Each figure records input hashes, the plotting-code hash, and the follow-up protocol hash. Presentation fixes may follow evaluation, but cannot change the frozen contrasts, endpoints, or case-selection rules.

1. **Method and data boundary:** received-report/generative-model/decision loop; horizon-paced resource ceiling and released checks; temporal explanation families; chronological real-data split. This figure is schematic and explicitly does not depict measured performance.
2. **Synthetic primary results:** all six methods across four regimes; eight corrected paired contrasts; error trajectory around fault onset; remaining energy across the horizon. The late endpoint remains visible beside the original early endpoint.
3. **Real measurements:** separate results for each held-out date; corrected date-level contrasts on untouched recordings; native versus injected-fault conditions; native error over time. Five dates, rather than individual readings, define primary uncertainty.
4. **Mechanisms and robustness:** full-versus-ablated early/late effects; half-budget, missingness, dependence, two-fault and repeated-exposure conditions; all five exposure cycles; invalid-generation frequency. Exploratory intervals are labeled 95% and distinguished from primary inference.
5. **Prespecified case traces:** median-effect synthetic drift and median-effect native real-transition windows. Show world-state predictions, requested sources, remaining resources or actual encoded measurements. All four core methods share the selected world/window, and blank request-raster positions denote waits.
6. **Supplemental adverse real case:** the native real-transition window with the largest segmented-minus-temporal-BED error. Keep this case even if the average effect is favorable.

Original-study figures and all failed hypotheses remain in the preserved first-study package and supplementary record. This is a separate follow-up, not a relabeling of the original experiments.

Completion note (after evaluation): five main figures were rendered. Only one held-out native window contains an occupancy transition, so the frozen median and least-favorable transition rules select the same favorable window. The supplementary figure explicitly identifies this duplicate selection and provides an enlarged view; it is not presented as an independent adverse outcome. The real-date figure includes the unfavorable 10 January date mean.
