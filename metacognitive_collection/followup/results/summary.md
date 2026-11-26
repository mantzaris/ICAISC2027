# Results in approximately 200 words

We tested two new approaches using frozen Qwen3-8B on the RTX PRO 4500: paced collection with evidence retention, and explicit temporal explanations of sensor faults versus genuine change. The follow-up completed 4,236 evaluation episodes using both synthetic worlds and real motion, CO2, light, and sound recordings. No model retraining was performed.

The temporal-explanation approach produced the strongest improvement. Compared with temporal BED, it reduced synthetic corruption error (squared probability error) by about 89% in both early and late periods, with corrected intervals supporting the differences. Native real-recording error was about 82% lower, although 88 of 89 test windows had no occupancy change. Exploratory tests also favored it under missing data, dependent verification, and two faulty sources.

The failures are important. Pacing alone did not establish primary improvement. Neither approach passed the genuine-change noninferiority requirements: average errors were comparable, but uncertainty was too large to exclude the specified harm margin. Real-data bootstrap comparisons favored temporal explanations, while secondary sign-flip tests across only five dates did not reject. Removing generated proposal weights actually improved early corruption performance, so the benefit cannot be credited to those weights.

This is a useful, reproducible system improvement, not proof of general metacognitive reliability. The paper includes the successful comparisons and failures; real-world generalization remains limited by one room, binary encodings, and assigned sensing costs.
