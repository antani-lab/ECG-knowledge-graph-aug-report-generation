# External ECG reporting results

These tables use only the [public aggregates](README.md). Each generator has its own matched sample. Panel A1 averages over ECGs using the original scores. Panel A2 averages over seven diagnoses after rescoring the same reports with a replacement parser. Both the metric and the parser differ.

## 1A1. Mean per-tracing recall (%)

| Generator | n | Sensor only | Fwd. | Pool | Graph | Shuf. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PULSE | 789 | 47.44 | 43.81 | 44.00 | 49.22 | 48.52 |
| ECG-Instruct | 783 | 40.21 | 36.38 | 36.19 | 40.08 | 40.66 |
| Llama | 761 | 0.00 | 2.63 | 3.09 | 7.49 | 7.07 |
| Qwen | 789 | 11.66 | 18.50 | 18.25 | 25.48 | 25.73 |

## 1A2. Seven-concept macro recall (%)

| Generator | n | Sensor only | Fwd. | Pool | Graph | Shuf. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PULSE | 789 | 45.20 | 36.26 | 37.54 | 41.60 | 42.14 |
| ECG-Instruct | 783 | 45.12 | 36.29 | 35.96 | 40.12 | 42.79 |
| Llama | 761 | 0.00 | 4.54 | 4.18 | 7.29 | 6.57 |
| Qwen | 789 | 5.11 | 10.94 | 7.77 | 10.27 | 11.62 |

## 1B. Mean positive assertions per report

| Generator | n | Sensor only | Fwd. | Pool | Graph | Shuf. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PULSE | 789 | 1.75 | 1.62 | 1.62 | 1.74 | 1.71 |
| ECG-Instruct | 783 | 1.58 | 1.59 | 1.62 | 1.69 | 1.67 |
| Llama | 761 | 0.27 | 0.27 | 0.26 | 0.48 | 0.44 |
| Qwen | 789 | 1.38 | 1.70 | 1.69 | 1.75 | 1.83 |

## 1B. Mean words per report

| Generator | n | Sensor only | Fwd. | Pool | Graph | Shuf. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PULSE | 789 | 62.8 | 55.8 | 56.2 | 58.8 | 58.0 |
| ECG-Instruct | 783 | 77.4 | 73.5 | 74.5 | 76.7 | 77.1 |
| Llama | 761 | 150.8 | 136.1 | 136.7 | 131.0 | 130.8 |
| Qwen | 789 | 211.1 | 205.4 | 204.3 | 194.4 | 197.3 |

## 2. Paired recall differences in percentage points

Each cell gives the estimate and its unadjusted 95% interval. These four-arm estimates come from [archived summaries](matched_controls.json). The two control journals are missing, so the intervals cannot be independently re-estimated. The Graph − Sel. contrast adds the entire association line, including the query reading. It does not isolate the links.

| Generator | n | Sel. − Pool | Graph − Sel. | Pool + Q − Pool | Graph − (Pool + Q) |
| --- | ---: | ---: | ---: | ---: | ---: |
| PULSE | 789 | 0.63 [-0.2, 1.5] | 4.58 [2.8, 6.5] | -18.97 [-21.9, -15.9] | 24.19 [21.2, 27.1] |
| ECG-Instruct | 788 | 0.44 [-0.4, 1.3] | 3.55 [2.2, 5.1] | 8.29 [6.3, 10.3] | -4.29 [-6.0, -2.7] |
| Llama | 768 | -0.85 [-1.8, 0.1] | 5.21 [3.4, 7.1] | 3.95 [2.1, 5.9] | 0.41 [-1.8, 2.5] |
| Qwen | 788 | 1.02 [-0.6, 2.7] | 6.22 [3.1, 9.4] | 16.88 [13.4, 20.4] | -9.64 [-12.4, -6.7] |

## Graph minus Pool after removing bradycardia-only ECGs

The share is the fraction of the full net gain attributable to ECGs with bradycardia as the only mapped target. The remaining sample includes ECGs with bradycardia and another target. These unadjusted intervals use 10,000 paired ECG bootstrap draws. Both selection and prompt content change in this comparison.

| Generator | Share of net gain | Remaining n | Difference (pp) | 95% interval |
| --- | ---: | ---: | ---: | ---: |
| PULSE | 80.2% | 446 | +1.83 | [-0.19, 3.92] |
| ECG-Instruct | 88.5% | 446 | +0.78 | [-0.56, 2.13] |
| Llama | 95.5% | 426 | +0.35 | [-1.88, 2.58] |
| Qwen | 63.2% | 446 | +4.71 | [2.35, 7.29] |

See the [rhythm and parser audits](audit_results.md) and [arm definitions](../README.md#experimental-arms).
