# homog3 summary (generated 2026-10-16 19:49)

Spec: `/work/v2/NEXT_B200_INSTRUCTIONS_2026-10-16.md`. Numbers only; read with the caveats in RUNBOOK.md. Set-level measures are means over 1,000 draws of 20 stories with distinct sources, with 95% intervals.

Stories: 1509; dropped simulated stories (< 15 non-empty contributions): 6.

## 1–2. Between-story measures (natural conditions)

**View `full`**

| measure              | HH                      | HA                      | AA-same                 | AA-cross                | AAx-self                | AAx-cross               | sim-control             | sim-solo                | sim-transplant          |
|:---------------------|:------------------------|:------------------------|:------------------------|:------------------------|:------------------------|:------------------------|:------------------------|:------------------------|:------------------------|
| vendi_qzhou          | 4.061 [3.669, 4.452]    | 4.509 [3.963, 5.098]    | 2.835 [2.426, 3.241]    | 3.178 [2.719, 3.657]    | 3.284 [3.003, 3.538]    | 3.139 [2.711, 3.600]    | 3.066 [2.622, 3.495]    | 3.223 [2.805, 3.687]    | 3.982 [3.413, 4.572]    |
| vendi_mpnet          | 10.406 [9.402, 11.297]  | 9.059 [7.564, 10.622]   | 4.498 [3.927, 5.073]    | 4.824 [4.195, 5.420]    | 5.080 [4.701, 5.437]    | 4.731 [4.234, 5.222]    | 5.151 [4.514, 5.846]    | 5.038 [4.359, 5.749]    | 7.802 [6.628, 9.046]    |
| mpd_minilm           | 0.628 [0.588, 0.667]    | 0.629 [0.565, 0.693]    | 0.421 [0.379, 0.460]    | 0.437 [0.394, 0.477]    | 0.464 [0.434, 0.486]    | 0.426 [0.391, 0.458]    | 0.444 [0.401, 0.488]    | 0.445 [0.401, 0.494]    | 0.574 [0.517, 0.635]    |
| topic_js             | 0.605 [0.561, 0.644]    | 0.607 [0.570, 0.644]    | 0.565 [0.533, 0.591]    | 0.542 [0.512, 0.569]    | 0.555 [0.539, 0.568]    | 0.537 [0.508, 0.565]    | 0.568 [0.540, 0.593]    | 0.574 [0.546, 0.601]    | 0.562 [0.532, 0.594]    |
| topic_entropy        | 4.805 [4.706, 4.905]    | 5.137 [5.055, 5.200]    | 5.118 [5.068, 5.158]    | 5.105 [5.051, 5.149]    | 5.130 [5.107, 5.153]    | 5.098 [5.046, 5.139]    | 5.104 [5.021, 5.161]    | 5.110 [5.025, 5.169]    | 5.129 [5.061, 5.187]    |
| arc_corr             | 0.890 [0.832, 0.938]    | 0.949 [0.859, 1.007]    | 0.947 [0.892, 0.987]    | 0.954 [0.900, 0.995]    | 0.955 [0.932, 0.973]    | 0.955 [0.907, 0.996]    | 0.960 [0.909, 0.998]    | 0.955 [0.903, 0.995]    | 0.953 [0.882, 0.997]    |
| xs_gain_gemma4_31b   | 0.046 [0.041, 0.051]    | 0.055 [0.046, 0.065]    | 0.068 [0.060, 0.077]    | 0.071 [0.064, 0.079]    | 0.078 [0.070, 0.084]    | 0.073 [0.067, 0.080]    | 0.066 [0.055, 0.077]    | 0.070 [0.059, 0.082]    | 0.058 [0.050, 0.066]    |
| formulaic_gemma4_31b | -1.471 [-1.557, -1.375] | -1.558 [-1.756, -1.379] | -1.975 [-2.133, -1.829] | -1.926 [-2.068, -1.783] | -1.997 [-2.084, -1.903] | -1.904 [-2.027, -1.780] | -2.027 [-2.185, -1.870] | -2.083 [-2.505, -1.818] | -2.096 [-2.285, -1.915] |
| distinct2            | 0.772 [0.759, 0.784]    | 0.814 [0.789, 0.837]    | 0.731 [0.685, 0.778]    | 0.748 [0.710, 0.781]    | 0.746 [0.723, 0.768]    | 0.747 [0.722, 0.771]    | 0.742 [0.701, 0.782]    | 0.732 [0.691, 0.773]    | 0.795 [0.764, 0.829]    |
| gzip                 | 0.395 [0.388, 0.402]    | 0.399 [0.388, 0.409]    | 0.361 [0.346, 0.375]    | 0.365 [0.353, 0.376]    | 0.366 [0.358, 0.373]    | 0.365 [0.355, 0.373]    | 0.365 [0.351, 0.377]    | 0.361 [0.349, 0.372]    | 0.386 [0.376, 0.397]    |

**View `cont`**

| measure            | HH                     | HA                    | AA-same              | AA-cross             | AAx-self             | AAx-cross            | sim-control          | sim-solo             | sim-transplant       |
|:-------------------|:-----------------------|:----------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|
| vendi_qzhou        | 4.078 [3.685, 4.472]   | 4.370 [3.886, 4.856]  | 2.956 [2.577, 3.320] | 3.043 [2.638, 3.431] | 3.117 [2.862, 3.369] | 3.006 [2.667, 3.349] | 3.093 [2.704, 3.478] | 3.106 [2.762, 3.483] | 3.412 [2.968, 3.879] |
| vendi_mpnet        | 10.632 [9.693, 11.505] | 9.049 [7.474, 10.693] | 4.689 [4.111, 5.291] | 4.908 [4.350, 5.496] | 5.160 [4.777, 5.501] | 4.821 [4.337, 5.322] | 5.316 [4.709, 5.968] | 5.208 [4.573, 5.920] | 7.736 [6.590, 8.933] |
| mpd_minilm         | 0.638 [0.598, 0.678]   | 0.633 [0.564, 0.700]  | 0.424 [0.383, 0.462] | 0.437 [0.398, 0.477] | 0.459 [0.432, 0.478] | 0.429 [0.394, 0.461] | 0.444 [0.402, 0.485] | 0.449 [0.406, 0.496] | 0.568 [0.512, 0.626] |
| topic_js           | 0.606 [0.562, 0.644]   | 0.609 [0.574, 0.646]  | 0.569 [0.539, 0.595] | 0.545 [0.517, 0.572] | 0.560 [0.544, 0.574] | 0.540 [0.512, 0.567] | 0.571 [0.544, 0.596] | 0.576 [0.547, 0.603] | 0.563 [0.534, 0.595] |
| topic_entropy      | 4.813 [4.717, 4.910]   | 5.136 [5.058, 5.201]  | 5.115 [5.064, 5.156] | 5.102 [5.050, 5.145] | 5.129 [5.106, 5.152] | 5.095 [5.043, 5.136] | 5.101 [5.023, 5.156] | 5.110 [5.027, 5.167] | 5.123 [5.056, 5.181] |
| arc_corr           | 0.889 [0.832, 0.939]   | 0.955 [0.862, 1.012]  | 0.953 [0.899, 0.993] | 0.956 [0.901, 0.996] | 0.957 [0.932, 0.975] | 0.956 [0.907, 0.997] | 0.963 [0.915, 1.001] | 0.956 [0.904, 0.997] | 0.962 [0.887, 1.005] |
| xs_gain_gemma4_31b | 0.051 [0.045, 0.056]   | 0.052 [0.043, 0.061]  | 0.068 [0.058, 0.078] | 0.068 [0.060, 0.075] | 0.066 [0.061, 0.070] | 0.070 [0.063, 0.078] | 0.063 [0.053, 0.073] | 0.061 [0.053, 0.069] | 0.051 [0.043, 0.058] |
| distinct2          | 0.777 [0.765, 0.790]   | 0.822 [0.799, 0.844]  | 0.742 [0.700, 0.787] | 0.760 [0.724, 0.791] | 0.756 [0.736, 0.779] | 0.759 [0.735, 0.784] | 0.753 [0.712, 0.793] | 0.743 [0.702, 0.784] | 0.797 [0.764, 0.831] |
| gzip               | 0.397 [0.391, 0.404]   | 0.402 [0.392, 0.412]  | 0.365 [0.349, 0.379] | 0.369 [0.357, 0.380] | 0.370 [0.363, 0.376] | 0.368 [0.360, 0.376] | 0.368 [0.355, 0.381] | 0.364 [0.352, 0.375] | 0.386 [0.376, 0.397] |

Permutation tests (mean pairwise similarity; positive diff = first group more alike; or difference in means):

| test | diff | p |
|---|---|---|
| qzhou|full|HA vs AA-same | -0.1128 | 0.0002 |
| qzhou|cont|HA vs AA-same | -0.0957 | 0.0002 |
| qzhou|ai_part|HA vs AA-same | -0.0649 | 0.0002 |
| mpnet|full|HA vs AA-same | -0.2326 | 0.0002 |
| mpnet|cont|HA vs AA-same | -0.2211 | 0.0002 |
| mpnet|ai_part|HA vs AA-same | -0.2367 | 0.0002 |
| minilm|full|HA vs AA-same | -0.2069 | 0.0002 |
| minilm|cont|HA vs AA-same | -0.2088 | 0.0002 |
| minilm|ai_part|HA vs AA-same | -0.2182 | 0.0002 |
| xs_gain_gemma4_31b|full|HA vs AA-same | -0.0130 | 0.0009998 |
| xs_gain_gemma4_31b|cont|HA vs AA-same | -0.0155 | 0.0002 |
| xs_gain_gemma4_31b|ai_part|HA vs AA-same | +0.0805 | 0.0002 |
| formulaic_gemma4_31b|full|HA vs AA-same | +0.4222 | 0.0002 |
| xs_gain_pythia69|full|HA vs AA-same | -0.0336 | 0.0002 |
| xs_gain_pythia69|cont|HA vs AA-same | -0.0200 | 0.0002 |
| xs_gain_pythia69|ai_part|HA vs AA-same | -0.0021 | 0.7598 |
| formulaic_pythia69|full|HA vs AA-same | +0.3290 | 0.0002 |
| topic_distinct|full|HA vs AA-same | +0.0431 | 0.0002 |
| topic_distinct|cont|HA vs AA-same | +0.0412 | 0.0002 |
| qzhou|full|HH vs AA-same | -0.0826 | 0.0003999 |
| qzhou|cont|HH vs AA-same | -0.0774 | 0.0002 |
| mpnet|full|HH vs AA-same | -0.2832 | 0.0002 |
| mpnet|cont|HH vs AA-same | -0.2793 | 0.0002 |
| minilm|full|HH vs AA-same | -0.2061 | 0.0002 |
| minilm|cont|HH vs AA-same | -0.2138 | 0.0002 |
| xs_gain_gemma4_31b|full|HH vs AA-same | -0.0222 | 0.0002 |
| xs_gain_gemma4_31b|cont|HH vs AA-same | -0.0174 | 0.0003999 |
| xs_gain_gemma4_31b|ai_part|HH vs AA-same | n/a | n/a |
| formulaic_gemma4_31b|full|HH vs AA-same | +0.5122 | 0.0002 |
| xs_gain_pythia69|full|HH vs AA-same | -0.0289 | 0.0002 |
| xs_gain_pythia69|cont|HH vs AA-same | -0.0159 | 0.006599 |
| xs_gain_pythia69|ai_part|HH vs AA-same | n/a | n/a |
| formulaic_pythia69|full|HH vs AA-same | +0.4470 | 0.0002 |
| topic_distinct|full|HH vs AA-same | +0.0401 | 0.0003999 |
| topic_distinct|cont|HH vs AA-same | +0.0367 | 0.0003999 |
| qzhou|full|HH vs HA | +0.0301 | 0.08078 |
| qzhou|cont|HH vs HA | +0.0183 | 0.2575 |
| mpnet|full|HH vs HA | -0.0506 | 0.07838 |
| mpnet|cont|HH vs HA | -0.0581 | 0.05539 |
| minilm|full|HH vs HA | +0.0007 | 0.978 |
| minilm|cont|HH vs HA | -0.0050 | 0.8608 |
| xs_gain_gemma4_31b|full|HH vs HA | -0.0092 | 0.04319 |
| xs_gain_gemma4_31b|cont|HH vs HA | -0.0019 | 0.6725 |
| xs_gain_gemma4_31b|ai_part|HH vs HA | n/a | n/a |
| formulaic_gemma4_31b|full|HH vs HA | +0.0900 | 0.3113 |
| xs_gain_pythia69|full|HH vs HA | +0.0047 | 0.3535 |
| xs_gain_pythia69|cont|HH vs HA | +0.0041 | 0.4407 |
| xs_gain_pythia69|ai_part|HH vs HA | n/a | n/a |
| formulaic_pythia69|full|HH vs HA | +0.1180 | 0.1328 |
| topic_distinct|full|HH vs HA | -0.0030 | 0.7684 |
| topic_distinct|cont|HH vs HA | -0.0046 | 0.6505 |
| qzhou|full|AAx-self vs AAx-cross | -0.0141 | 0.5119 |
| qzhou|cont|AAx-self vs AAx-cross | -0.0144 | 0.4373 |
| qzhou|ai_part|AAx-self vs AAx-cross | -0.0141 | 0.5119 |
| mpnet|full|AAx-self vs AAx-cross | -0.0259 | 0.2252 |
| mpnet|cont|AAx-self vs AAx-cross | -0.0246 | 0.2428 |
| mpnet|ai_part|AAx-self vs AAx-cross | -0.0259 | 0.2252 |
| minilm|full|AAx-self vs AAx-cross | -0.0365 | 0.1244 |
| minilm|cont|AAx-self vs AAx-cross | -0.0288 | 0.2068 |
| minilm|ai_part|AAx-self vs AAx-cross | -0.0365 | 0.1244 |
| xs_gain_gemma4_31b|full|AAx-self vs AAx-cross | +0.0047 | 0.3709 |
| xs_gain_gemma4_31b|cont|AAx-self vs AAx-cross | -0.0047 | 0.3285 |
| xs_gain_gemma4_31b|ai_part|AAx-self vs AAx-cross | -0.0137 | 0.002999 |
| formulaic_gemma4_31b|full|AAx-self vs AAx-cross | -0.0905 | 0.2863 |
| xs_gain_pythia69|full|AAx-self vs AAx-cross | -0.0173 | 0.0132 |
| xs_gain_pythia69|cont|AAx-self vs AAx-cross | -0.0397 | 0.0002 |
| xs_gain_pythia69|ai_part|AAx-self vs AAx-cross | -0.0366 | 0.0002 |
| formulaic_pythia69|full|AAx-self vs AAx-cross | -0.0838 | 0.2318 |
| topic_distinct|full|AAx-self vs AAx-cross | +0.0180 | 0.0246 |
| topic_distinct|cont|AAx-self vs AAx-cross | +0.0203 | 0.0114 |
| qzhou|full|AA-same vs AA-cross | +0.0252 | 0.08978 |
| qzhou|cont|AA-same vs AA-cross | +0.0035 | 0.7832 |
| qzhou|ai_part|AA-same vs AA-cross | +0.0252 | 0.08978 |
| mpnet|full|AA-same vs AA-cross | +0.0162 | 0.2555 |
| mpnet|cont|AA-same vs AA-cross | +0.0072 | 0.6097 |
| mpnet|ai_part|AA-same vs AA-cross | +0.0162 | 0.2555 |
| minilm|full|AA-same vs AA-cross | +0.0150 | 0.3339 |
| minilm|cont|AA-same vs AA-cross | +0.0128 | 0.3919 |
| minilm|ai_part|AA-same vs AA-cross | +0.0150 | 0.3339 |
| xs_gain_gemma4_31b|full|AA-same vs AA-cross | -0.0032 | 0.3241 |
| xs_gain_gemma4_31b|cont|AA-same vs AA-cross | +0.0004 | 0.8934 |
| xs_gain_gemma4_31b|ai_part|AA-same vs AA-cross | -0.0034 | 0.2935 |
| formulaic_gemma4_31b|full|AA-same vs AA-cross | -0.0524 | 0.3699 |
| xs_gain_pythia69|full|AA-same vs AA-cross | -0.0145 | 0.0022 |
| xs_gain_pythia69|cont|AA-same vs AA-cross | -0.0219 | 0.0002 |
| xs_gain_pythia69|ai_part|AA-same vs AA-cross | -0.0173 | 0.0005999 |
| formulaic_pythia69|full|AA-same vs AA-cross | -0.0336 | 0.4779 |
| topic_distinct|full|AA-same vs AA-cross | +0.0230 | 0.0002 |
| topic_distinct|cont|AA-same vs AA-cross | +0.0233 | 0.0002 |

## 1 and 3. Link tests: within-story dynamics → between-story homogeneity

Tests other than the pre-specified ones: 1960; passing FDR .05: 91.

**Pre-specified AA hypothesis** (more negative transience → more typical; expected beta < 0 for typical, > 0 for distinct):

| cond      | outcome        | predictor                  |   n |    beta |     se |      p |     rho |
|:----------|:---------------|:---------------------------|----:|--------:|-------:|-------:|--------:|
| AA-cross  | distinct_qzhou | adj_dist_mpnet_mean        | 101 |  0.3317 | 0.1073 | 0.002  |  0.2925 |
| AA-pooled | distinct_qzhou | adj_dist_mpnet_mean        | 181 |  0.4694 | 0.0814 | 0      |  0.4218 |
| AA-same   | distinct_qzhou | adj_dist_mpnet_mean        |  80 |  0.6221 | 0.1377 | 0      |  0.5494 |
| AA-cross  | typical_qzhou  | adj_dist_mpnet_mean        | 101 | -0.3318 | 0.1073 | 0.002  | -0.2925 |
| AA-pooled | typical_qzhou  | adj_dist_mpnet_mean        | 181 | -0.4694 | 0.0814 | 0      | -0.4218 |
| AA-same   | typical_qzhou  | adj_dist_mpnet_mean        |  80 | -0.6222 | 0.1376 | 0      | -0.5494 |
| AA-cross  | distinct_qzhou | adj_sim_mpnet_mean         | 101 |  0.0062 | 0.1497 | 0.9668 | -0.2925 |
| AA-pooled | distinct_qzhou | adj_sim_mpnet_mean         | 181 | -0.1345 | 0.1092 | 0.2178 | -0.4218 |
| AA-same   | distinct_qzhou | adj_sim_mpnet_mean         |  80 | -0.3522 | 0.1631 | 0.0308 | -0.5494 |
| AA-cross  | typical_qzhou  | adj_sim_mpnet_mean         | 101 | -0.0062 | 0.1497 | 0.9669 |  0.2925 |
| AA-pooled | typical_qzhou  | adj_sim_mpnet_mean         | 181 |  0.1345 | 0.1092 | 0.2179 |  0.4218 |
| AA-same   | typical_qzhou  | adj_sim_mpnet_mean         |  80 |  0.3521 | 0.163  | 0.0308 |  0.5494 |
| AA-cross  | distinct_qzhou | novelty_gemma4_31b_mean    | 101 | -0.3891 | 0.1842 | 0.0346 | -0.0988 |
| AA-pooled | distinct_qzhou | novelty_gemma4_31b_mean    | 181 | -0.304  | 0.1406 | 0.0306 | -0.1412 |
| AA-same   | distinct_qzhou | novelty_gemma4_31b_mean    |  80 | -0.5492 | 0.2482 | 0.0269 | -0.2685 |
| AA-cross  | typical_qzhou  | novelty_gemma4_31b_mean    | 101 |  0.3892 | 0.1841 | 0.0345 |  0.0988 |
| AA-pooled | typical_qzhou  | novelty_gemma4_31b_mean    | 181 |  0.3041 | 0.1406 | 0.0306 |  0.1412 |
| AA-same   | typical_qzhou  | novelty_gemma4_31b_mean    |  80 |  0.5493 | 0.2481 | 0.0269 |  0.2685 |
| AA-cross  | distinct_qzhou | novelty_pythia69_mean      | 101 | -0.1745 | 0.1289 | 0.176  | -0.0915 |
| AA-pooled | distinct_qzhou | novelty_pythia69_mean      | 181 | -0.0267 | 0.0837 | 0.7496 | -0.0642 |
| AA-same   | distinct_qzhou | novelty_pythia69_mean      |  80 |  0.083  | 0.1027 | 0.4193 | -0.0914 |
| AA-cross  | typical_qzhou  | novelty_pythia69_mean      | 101 |  0.1745 | 0.1289 | 0.176  |  0.0915 |
| AA-pooled | typical_qzhou  | novelty_pythia69_mean      | 181 |  0.0267 | 0.0837 | 0.7494 |  0.0642 |
| AA-same   | typical_qzhou  | novelty_pythia69_mean      |  80 | -0.0829 | 0.1027 | 0.4196 |  0.0914 |
| AA-cross  | distinct_qzhou | transience_gemma4_31b_mean | 101 | -0.0097 | 0.119  | 0.9349 |  0.0302 |
| AA-pooled | distinct_qzhou | transience_gemma4_31b_mean | 181 |  0.0224 | 0.0919 | 0.8071 | -0.0664 |
| AA-same   | distinct_qzhou | transience_gemma4_31b_mean |  80 | -0.0297 | 0.158  | 0.8509 | -0.265  |
| AA-cross  | typical_qzhou  | transience_gemma4_31b_mean | 101 |  0.0097 | 0.119  | 0.9348 | -0.0302 |
| AA-pooled | typical_qzhou  | transience_gemma4_31b_mean | 181 | -0.0224 | 0.0919 | 0.8073 |  0.0664 |
| AA-same   | typical_qzhou  | transience_gemma4_31b_mean |  80 |  0.0298 | 0.158  | 0.8507 |  0.265  |
| AA-cross  | distinct_qzhou | transience_pythia69_mean   | 101 | -0.138  | 0.1056 | 0.1913 | -0.1698 |
| AA-pooled | distinct_qzhou | transience_pythia69_mean   | 181 | -0.1424 | 0.0729 | 0.0507 | -0.1995 |
| AA-same   | distinct_qzhou | transience_pythia69_mean   |  80 | -0.179  | 0.1102 | 0.1045 | -0.2489 |
| AA-cross  | typical_qzhou  | transience_pythia69_mean   | 101 |  0.138  | 0.1056 | 0.1913 |  0.1698 |
| AA-pooled | typical_qzhou  | transience_pythia69_mean   | 181 |  0.1424 | 0.0729 | 0.0507 |  0.1995 |
| AA-same   | typical_qzhou  | transience_pythia69_mean   |  80 |  0.1789 | 0.1102 | 0.1046 |  0.2489 |

Passing FDR:

| view   | outcome        | predictor               | cond      |   n |    beta |   p |   p_fdr |
|:-------|:---------------|:------------------------|:----------|----:|--------:|----:|--------:|
| full   | distinct_topic | novelty_gemma4_31b_mean | AA-pooled | 181 | -0.758  |   0 |  0      |
| full   | typical_qzhou  | drift_lag1_mpnet        | AA-pooled | 181 | -0.4692 |   0 |  0      |
| full   | distinct_qzhou | drift_lag1_mpnet        | AA-pooled | 181 |  0.4692 |   0 |  0      |
| cont   | typical_qzhou  | modellike_pythia69_mean | AA-same   |  80 | -1.5882 |   0 |  0      |
| cont   | distinct_qzhou | modellike_pythia69_mean | AA-same   |  80 |  1.5874 |   0 |  0      |
| cont   | distinct_topic | novelty_gemma4_31b_mean | AA-pooled | 181 | -0.754  |   0 |  0      |
| full   | typical_qzhou  | roll_div_mpnet_mean     | AA-pooled | 181 | -0.4643 |   0 |  0.0001 |
| full   | distinct_qzhou | roll_div_mpnet_mean     | AA-pooled | 181 |  0.4642 |   0 |  0.0001 |
| cont   | typical_mpnet  | adj_sim_qzhou_mean      | HA        | 100 | -0.3663 |   0 |  0.0002 |
| cont   | distinct_mpnet | adj_sim_qzhou_mean      | HA        | 100 |  0.3662 |   0 |  0.0002 |
| full   | typical_qzhou  | within_div_mpnet        | AA-pooled | 181 | -0.408  |   0 |  0.0002 |
| full   | distinct_qzhou | within_div_mpnet        | AA-pooled | 181 |  0.4079 |   0 |  0.0002 |
| full   | typical_qzhou  | modellike_pythia69_mean | AA-same   |  80 | -1.2257 |   0 |  0.0002 |
| full   | distinct_qzhou | modellike_pythia69_mean | AA-same   |  80 |  1.2251 |   0 |  0.0002 |
| full   | typical_qzhou  | drift_lag1_mpnet        | AA-same   |  80 | -0.6226 |   0 |  0.0007 |
| full   | distinct_qzhou | drift_lag1_mpnet        | AA-same   |  80 |  0.6224 |   0 |  0.0007 |
| full   | typical_mpnet  | dup_rate_qzhou          | AA-same   |  80 |  0.2628 |   0 |  0.0007 |
| full   | distinct_mpnet | dup_rate_qzhou          | AA-same   |  80 | -0.2626 |   0 |  0.0007 |
| cont   | typical_mpnet  | novelty_gemma4_31b_mean | AA-pooled | 181 |  0.529  |   0 |  0.0007 |
| cont   | distinct_mpnet | novelty_gemma4_31b_mean | AA-pooled | 181 | -0.5289 |   0 |  0.0007 |

## 4. Growing transplant

Dose curves (k = 0 → 14; reference = the original stories):

| key                           |   slope_log1p_k |     r2 |   rho_k |     k0 |     k14 |   reference |   first_cut_within_reference |
|:------------------------------|----------------:|-------:|--------:|-------:|--------:|------------:|-----------------------------:|
| ha|ai_part|arc_corr           |          0.0177 | 0.4635 |  0.4667 | 0.914  |  0.9923 |      0.9827 |                            1 |
| ha|ai_part|mpd_minilm         |          0.0836 | 0.8369 |  0.95   | 0.3864 |  0.671  |      0.6684 |                           10 |
| ha|ai_part|mpd_qzhou          |          0.0335 | 0.5289 |  0.6833 | 0.2021 |  0.3335 |      0.2695 |                            1 |
| ha|ai_part|topic_js           |          0.05   | 0.8962 |  0.9833 | 0.5486 |  0.6912 |      0.6111 |                            3 |
| ha|ai_part|vendi_mpnet        |          1.8162 | 0.8277 |  0.9    | 4.1425 | 10.3506 |      9.8644 |                           10 |
| ha|ai_part|vendi_qzhou        |          0.4907 | 0.5404 |  0.7    | 2.6083 |  4.5856 |      3.5745 |                            1 |
| ha|ai_part|xs_gain_gemma4_31b |          0.0131 | 0.3701 |  0.7167 | 0.0645 |  0.1074 |      0.1394 |                          nan |
| ha|full|arc_corr              |          0.0159 | 0.4427 |  0.45   | 0.914  |  0.9843 |      0.9788 |                            1 |
| ha|full|mpd_minilm            |          0.0741 | 0.7655 |  0.9833 | 0.3864 |  0.6329 |      0.661  |                           10 |
| ha|full|mpd_qzhou             |          0.0361 | 0.7696 |  0.8    | 0.2021 |  0.3315 |      0.3388 |                           10 |
| ha|full|topic_js              |          0.0121 | 0.5766 |  0.5167 | 0.5486 |  0.5771 |      0.589  |                            1 |
| ha|full|vendi_mpnet           |          1.5303 | 0.7519 |  0.9167 | 4.1425 |  9.4231 |      9.9304 |                           10 |
| ha|full|vendi_qzhou           |          0.5391 | 0.7818 |  0.8    | 2.6083 |  4.5373 |      4.6516 |                           10 |
| ha|full|xs_gain_gemma4_31b    |         -0.0051 | 0.5116 | -0.5167 | 0.0689 |  0.0513 |      0.0504 |                            1 |
| ha|window6|arc_corr           |          0.0206 | 0.615  |  0.7833 | 0.9327 |  0.9923 |      0.9834 |                            1 |
| ha|window6|mpd_minilm         |          0.0514 | 0.4675 |  0.3    | 0.4826 |  0.671  |      0.736  |                          nan |
| ha|window6|mpd_qzhou          |          0.0175 | 0.1758 | -0.3667 | 0.2623 |  0.3335 |      0.3943 |                            2 |
| ha|window6|topic_js           |          0.0028 | 0.0401 |  0.1    | 0.7073 |  0.6912 |      0.6997 |                            1 |
| ha|window6|vendi_mpnet        |          1.3261 | 0.5058 |  0.4333 | 5.6644 | 10.3506 |     12.2681 |                          nan |
| ha|window6|vendi_qzhou        |          0.299  | 0.1765 | -0.2833 | 3.3146 |  4.5856 |      5.6571 |                            2 |
| ha|window6|xs_gain_gemma4_31b |         -0.0154 | 0.5307 | -0.6167 | 0.1652 |  0.1008 |      0.1074 |                            3 |
| hh|ai_part|arc_corr           |          0.003  | 0.0271 |  0.1667 | 0.9471 |  0.9544 |    nan      |                          nan |
| hh|ai_part|mpd_minilm         |          0.0769 | 0.8453 |  0.85   | 0.4215 |  0.6654 |    nan      |                          nan |
| hh|ai_part|mpd_qzhou          |          0.0293 | 0.4441 |  0.6333 | 0.2192 |  0.3541 |    nan      |                          nan |
| hh|ai_part|topic_js           |          0.0554 | 0.9034 |  0.9833 | 0.565  |  0.7164 |    nan      |                          nan |
| hh|ai_part|vendi_mpnet        |          1.9807 | 0.9124 |  1      | 4.4975 | 10.8387 |    nan      |                          nan |
| hh|ai_part|vendi_qzhou        |          0.437  | 0.4355 |  0.6333 | 2.8351 |  4.9002 |    nan      |                          nan |
| hh|ai_part|xs_gain_gemma4_31b |          0.0165 | 0.3453 |  0.65   | 0.07   |  0.13   |    nan      |                          nan |
| hh|full|arc_corr              |         -0.0121 | 0.4173 | -0.5    | 0.9471 |  0.8996 |      0.8895 |                            1 |
| hh|full|mpd_minilm            |          0.0593 | 0.6735 |  0.8833 | 0.4215 |  0.6188 |      0.6276 |                            1 |
| hh|full|mpd_qzhou             |          0.0241 | 0.3635 |  0.1    | 0.2192 |  0.3112 |      0.302  |                            1 |
| hh|full|topic_js              |          0.0261 | 0.8485 |  0.8167 | 0.565  |  0.6236 |      0.6051 |                            1 |
| hh|full|vendi_mpnet           |          1.7646 | 0.8682 |  1      | 4.4975 | 10.0663 |     10.4061 |                            8 |
| hh|full|vendi_qzhou           |          0.3584 | 0.3601 |  0.1    | 2.8351 |  4.1944 |      4.0614 |                            1 |
| hh|full|xs_gain_gemma4_31b    |         -0.0018 | 0.1246 | -0.35   | 0.0697 |  0.0572 |      0.0458 |                          nan |
| hh|window6|arc_corr           |          0.0009 | 0.0022 | -0.2167 | 0.948  |  0.9544 |      0.8914 |                           14 |
| hh|window6|mpd_minilm         |          0.0396 | 0.4604 |  0.3333 | 0.5281 |  0.6654 |      0.7278 |                            8 |
| hh|window6|mpd_qzhou          |          0.0159 | 0.1999 | -0.2833 | 0.2789 |  0.3541 |      0.3555 |                            2 |
| hh|window6|topic_js           |          0.0041 | 0.1258 |  0.3333 | 0.7191 |  0.7164 |      0.7119 |                            2 |
| hh|window6|vendi_mpnet        |          1.3093 | 0.5424 |  0.7667 | 6.3586 | 10.8387 |     13.2076 |                          nan |
| hh|window6|vendi_qzhou        |          0.2743 | 0.1979 | -0.2833 | 3.5764 |  4.9002 |      4.9269 |                            2 |
| hh|window6|xs_gain_gemma4_31b |         -0.0115 | 0.2912 | -0.1667 | 0.1714 |  0.1307 |      0.0989 |                            8 |

Decay of the human effect (excess over the k = 0 pool at the same position, by contributions since the last human one):

| key                      |   excess_lag1 |   first_lag_at_aa_level |      a |     tau |   half_life | note                                        |
|:-------------------------|--------------:|------------------------:|-------:|--------:|------------:|:--------------------------------------------|
| ha|js_attr               |        -0.003 |                       1 | -0.006 |   2.89  |       2.003 | nan                                         |
| ha|novelty_gemma4_31b    |         0.391 |                       2 |  0.396 |   0.633 |       0.439 | nan                                         |
| ha|novelty_pythia69      |         0.276 |                       3 |  0.293 |   2.637 |       1.828 | nan                                         |
| ha|roll_div_mpnet        |         0.115 |                     nan |  0.102 |  10.434 |       7.232 | nan                                         |
| ha|roll_div_qzhou        |         0.001 |                       1 |  0.004 |   2.97  |       2.058 | nan                                         |
| ha|roll_range_resolution |         0.002 |                       1 |  0.002 | nan     |     nan     | at AA level from the second AI contribution |
| ha|roll_range_sentiment  |         0.011 |                       2 |  0.011 | nan     |     nan     | no decay within the story                   |
| ha|roll_range_tension    |         0.016 |                       2 |  0.015 | nan     |     nan     | no decay within the story                   |
| hh|js_attr               |         0.026 |                       1 |  0.018 | nan     |     nan     | no decay within the story                   |
| hh|novelty_gemma4_31b    |         0.782 |                       3 |  0.782 |   0.728 |       0.505 | nan                                         |
| hh|novelty_pythia69      |         0.533 |                       6 |  0.521 |   2.325 |       1.612 | nan                                         |
| hh|roll_div_mpnet        |         0.087 |                     nan |  0.08  |  12.782 |       8.86  | nan                                         |
| hh|roll_div_qzhou        |        -0.007 |                       1 | -0.007 |   0.548 |       0.38  | nan                                         |
| hh|roll_range_resolution |         0.008 |                       1 |  0.007 |  11.275 |       7.815 | nan                                         |
| hh|roll_range_sentiment  |         0.032 |                     nan |  0.027 |  26.203 |      18.162 | nan                                         |
| hh|roll_range_tension    |         0.027 |                      11 |  0.027 |  15.378 |      10.659 | nan                                         |

Source tracking (percentile rank of the own source; chance = .5):

| key          |   n |   pct_rank |   share_rank1 |   own_minus_other |   p_vs_chance |
|:-------------|----:|-----------:|--------------:|------------------:|--------------:|
| mpnet|ha|k01 |  40 |      0.926 |         0.675 |             0.212 |             0 |
| mpnet|ha|k02 |  40 |      0.956 |         0.675 |             0.219 |             0 |
| mpnet|ha|k03 |  39 |      0.949 |         0.821 |             0.241 |             0 |
| mpnet|ha|k04 |  39 |      0.969 |         0.795 |             0.242 |             0 |
| mpnet|ha|k06 |  39 |      0.966 |         0.795 |             0.273 |             0 |
| mpnet|ha|k08 |  39 |      0.975 |         0.821 |             0.293 |             0 |
| mpnet|ha|k10 |  40 |      0.985 |         0.825 |             0.289 |             0 |
| mpnet|ha|k14 |  39 |      0.978 |         0.821 |             0.297 |             0 |
| mpnet|hh|k01 |  72 |      0.894 |         0.361 |             0.17  |             0 |
| mpnet|hh|k02 |  72 |      0.936 |         0.542 |             0.21  |             0 |
| mpnet|hh|k03 |  72 |      0.934 |         0.528 |             0.22  |             0 |
| mpnet|hh|k04 |  71 |      0.942 |         0.577 |             0.227 |             0 |
| mpnet|hh|k06 |  72 |      0.964 |         0.708 |             0.245 |             0 |
| mpnet|hh|k08 |  72 |      0.971 |         0.708 |             0.248 |             0 |
| mpnet|hh|k10 |  72 |      0.973 |         0.75  |             0.253 |             0 |
| mpnet|hh|k14 |  72 |      0.956 |         0.653 |             0.263 |             0 |
| qzhou|ha|k01 |  40 |      0.937 |         0.675 |             0.057 |             0 |
| qzhou|ha|k02 |  40 |      0.943 |         0.625 |             0.059 |             0 |
| qzhou|ha|k03 |  39 |      0.966 |         0.846 |             0.069 |             0 |
| qzhou|ha|k04 |  39 |      0.95  |         0.769 |             0.065 |             0 |
| qzhou|ha|k06 |  39 |      0.968 |         0.744 |             0.074 |             0 |
| qzhou|ha|k08 |  39 |      0.972 |         0.846 |             0.085 |             0 |
| qzhou|ha|k10 |  40 |      0.981 |         0.85  |             0.082 |             0 |
| qzhou|ha|k14 |  39 |      0.976 |         0.641 |             0.09  |             0 |
| qzhou|hh|k01 |  72 |      0.863 |         0.389 |             0.036 |             0 |
| qzhou|hh|k02 |  72 |      0.923 |         0.569 |             0.044 |             0 |
| qzhou|hh|k03 |  72 |      0.931 |         0.472 |             0.046 |             0 |
| qzhou|hh|k04 |  71 |      0.928 |         0.493 |             0.047 |             0 |
| qzhou|hh|k06 |  72 |      0.946 |         0.625 |             0.05  |             0 |
| qzhou|hh|k08 |  72 |      0.96  |         0.625 |             0.054 |             0 |
| qzhou|hh|k10 |  72 |      0.965 |         0.625 |             0.054 |             0 |
| qzhou|hh|k14 |  72 |      0.97  |         0.625 |             0.062 |             0 |

Arms at equal human words:

| embedder   | outcome   |   n |   slope_hh |   diff_ha |   p_interaction |
|:-----------|:----------|----:|-----------:|----------:|----------------:|
| qzhou      | sim_aa    | 890 |    -0.0211 |    0.012  |          0.0339 |
| qzhou      | distinct  | 890 |     0.025  |   -0.0284 |          0      |
| mpnet      | sim_aa    | 890 |    -0.0432 |   -0.0052 |          0.687  |
| mpnet      | distinct  | 890 |     0.0354 |   -0.001  |          0.8849 |

## Extras

mix_solo vs dyads (16-model AUT study):

```
{
 "n_pairs": 120,
 "within_div": {
  "dyad": 0.7848359710971515,
  "mix_solo": 0.7811676211158435,
  "diff": 0.0036683499813079936,
  "p_wilcoxon": 0.12105261319322214
 },
 "dup_rate": {
  "dyad": 0.0023703703703703703,
  "mix_solo": 0.004814814814814814,
  "diff": -0.0024444444444444444,
  "p_wilcoxon": 2.8911569997732207e-06
 },
 "distinct": {
  "dyad": 0.38475865074257437,
  "mix_solo": 0.34305288844469317,
  "diff": 0.041705762297881185,
  "p_wilcoxon": 2.705155098565656e-19
 }
}
```

RQ2'' slopes by condition:

```
{
 "AA-cross": {
  "resonance": 1.0748433645180535,
  "transience": -0.07484336451805385,
  "n": 1918
 },
 "AA-same": {
  "resonance": 1.0910190271053686,
  "transience": -0.09101902710536874,
  "n": 1519
 },
 "HA": {
  "resonance": 1.186160199701638,
  "transience": -0.18616019970163863,
  "n": 1654
 },
 "HH": {
  "resonance": 1.0823193795568324,
  "transience": -0.08231937955683206,
  "n": 684
 }
}
```

Supporting: plot extraction (Qwen-2.5-7B-Instruct):

| group     |   n |   plot_vendi |   simpson_ending |
|:----------|----:|-------------:|-----------------:|
| AA-cross  | 101 |         7.98 |            0.352 |
| AA-same   |  80 |         7.34 |            0.357 |
| HA        | 100 |        11.31 |            0.266 |
| HH        |  36 |        12.94 |            0.222 |
| gt-ha-k01 |  40 |        13    |            0.463 |
| gt-ha-k02 |  40 |        11.75 |            0.367 |
| gt-ha-k03 |  39 |        12.46 |            0.407 |
| gt-ha-k04 |  39 |        12.24 |            0.379 |
| gt-ha-k06 |  39 |        12.63 |            0.483 |
| gt-ha-k08 |  39 |        12.84 |            0.35  |
| gt-ha-k10 |  40 |        13.07 |            0.389 |
| gt-ha-k14 |  39 |        12.87 |            0.362 |
| gt-hh-k01 |  72 |        12.81 |            0.479 |
| gt-hh-k02 |  72 |        12.58 |            0.437 |
| gt-hh-k03 |  72 |        12.8  |            0.486 |
| gt-hh-k04 |  71 |        12.69 |            0.513 |
| gt-hh-k06 |  72 |        12.98 |            0.548 |
| gt-hh-k08 |  72 |        12.7  |            0.512 |
| gt-hh-k10 |  72 |        13.11 |            0.592 |
| gt-hh-k14 |  72 |        12.82 |            0.378 |

## Checks

- Consistency with the v2 turn scores (mean absolute difference, bits): {'gemma4_31b': {'n': 6092, 'mad_s_ctx': 0.0026927856888648953, 'mad_s_bos': 0.002165938433423609}, 'pythia69': {'n': 6092, 'mad_s_ctx': 0.004381527927308512, 'mad_s_bos': 0.007256386746564979}}
- Topic model: KeyNMF, K = 40 (close call: True); scores [{'K': 20, 'coherence': 0.43689337372779846, 'diversity': 0.7025974988937378, 'interpretability': 0.5540398955345154, 'coverage': 0.4530540406703949}, {'K': 30, 'coherence': 0.4255319833755493, 'diversity': 0.7116749882698059, 'interpretability': 0.550309419631958, 'coverage': 0.4678628444671631}, {'K': 40, 'coherence': 0.42713141441345215, 'diversity': 0.7204440236091614, 'interpretability': 0.5547289848327637, 'coverage': 0.4832969605922699}]