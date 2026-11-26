# Real measurements and provenance

`Occupancy_Estimation.csv` is the unchanged UCI **Room Occupancy Estimation** dataset by Singh and Chaudhari (2018), DOI [10.24432/C5P605](https://doi.org/10.24432/C5P605), distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original download and SHA-256 hashes are recorded in `provenance.json`. Attribution and this modification description accompany redistributed copies.

The file has 10,129 records and seven distinct calendar dates. This differs from the repository narrative's statement of four collection days; our split follows the actual CSV timestamps. December 22, 2017 is calibration, December 23 is development, and the five later dates are held out. Nonoverlapping 64-record windows never cross calendar dates or gaps longer than 90 seconds. This yields 43 development windows and 89 test windows. No occupancy label selects a window.

The target is manually recorded occupancy count greater than zero. Fixed encodings are: A, either PIR above 0.5; B, CO2 above 500 ppm; C, maximum light above 100 lux; D, maximum sound above 0.1 volts. Thresholds were set before inspecting conditional calibration counts. No classifier is fitted. CUDA calculates calibration counts from the first date only; the frozen LLM uses those descriptions to generate response probabilities. Calibration labels never enter later policy histories.

Native evaluation uses actual encoded measurements unchanged. Additional drift and reversal experiments modify encoded reports and are explicitly **semi-synthetic**. The sensing prices, request delays, active-check cap, and relative channel availability are experimental constraints; they were not measured from the physical deployment. D is sound, with no independence or perfect-accuracy assumption. Evaluation uses later manually recorded labels, which are never exposed to the agent.

The shared logger assigns native windows an evaluator-only boundary at epoch 16 for compatibility with generic summary fields. It is not an annotated physical fault onset. The native primary endpoint is `after_warmup_brier` over epochs 16–63; generic post-event or recovery fields must not be interpreted as recovery from a naturally observed sensor failure. Every window restarts the belief and resource budget.

Real results use recording dates as the primary resampling units, with an equal-date mean. Five dates from one room provide limited generalization evidence. Window-level and contiguous-block summaries are descriptive sensitivity analyses, not thousands of independent measurements.
