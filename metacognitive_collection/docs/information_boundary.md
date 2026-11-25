# Agent information boundary

The simulator creates all potential readings on CUDA before a policy acts. A request commits a forecast, pays every applicable resource cost, and queues metadata. The reading value is revealed only at arrival. The queue stores no value, and the agent receives no unrequested sample, intervention time, regime label, fault identity, world seed, or hidden state.

Agent prompts contain the current epoch and horizon, remaining resources, received measurements with acquisition/arrival times and committed forecasts, pending-request metadata, the previous generated revision, and the arm's declared error summary. All arms can read the same raw evidence underlying summaries. Evidence IDs in generated explanations must resolve to received observations. Generated text is never executed.

State forecasts and acquisition scores use only the generated belief, the fixed model-elicited likelihood table, and received evidence. The evaluator's true state enters a separate loss stream after the forecast. No evaluation loss is returned to the agent. Forecast errors used in memory compare predicted sensor readings with later received sensor readings; they do not compare with hidden environmental truth.

The candidate diagnostic D is a noisy measurement with a two-epoch delay and an active-measurement cap. It is not an oracle. Source C can return a stale acquisition; requesting the same source/acquisition pair twice is prohibited. Missing values are neither zero readings nor evidence of health. Worst-case declared delay controls feasibility; expected delay controls ranking.

Every decision record contains generated text, prompt checksum, normalized belief, cited evidence, source residuals, gate, component information gains, cost denominator, feasibility, nondominated options, and action. Replay checks recompute the numeric ranking and committed forecasts without reading evaluator labels. This establishes procedural reproducibility, not the faithfulness of every generated sentence to internal model reasoning.

The benchmark is a synthetic binary environmental-monitoring proxy. It does not process satellite pixels, acoustic waveforms, SIGINT, AIS, real targets, or operational collection systems. Resource units and simulated epochs are abstract. Claims about deployment require a separate study.

## Numerical precision of shared feedback

All arms receive the same retained observation IDs and the same committed forecasts. Raw prompt forecasts are serialized to four decimal places; error summaries are calculated from the full stored forecast and rounded to three decimals. The controls therefore match underlying evidence, not bit-identical arithmetic precision. The executable numerical monitor uses full stored values. Prompt hashes and both serializations are retained for replay.
