# Supplementary audits

## Parser agreement

The study author confirmed on 25 December 2026 that the annotator for the 200-report parser audit was a human expert (a clinician). The archived conventions attribute the annotations to an AI assistant. The discrepancy remains unresolved in the source records. The counts below are unchanged from the archived analysis.

The audit used written rules to score positive findings in report text. The annotator could not see the generator, study arm or parser predictions. Positive mentions count even if contradicted elsewhere. Uncertain or negated mentions alone do not count. The balanced sample contains five reports in each of 40 cohort × model × main-arm strata. The additional 70 targeted Llama reports are excluded. Replaying the archived sampling procedure with seed 43 reproduced all 270 report texts in their blinded order.

|Concept set|True positives|False positives|False negatives|Precision|Recall|
|---|---:|---:|---:|---:|---:|
|All 12 concepts|166|92|88|64.3%|65.4%|
|Seven diagnostic targets|99|24|31|80.5%|76.2%|

The positive and negative decisions in this table use the report annotations as the reference. They do not establish diagnostic accuracy. The seven-target calculation pools decisions for atrial fibrillation, atrial flutter, bradycardia, tachycardia, conduction abnormality, infarction and QT abnormality.

|Main arm, 40 reports each|Parser assertions|Reference annotations|Same count|Parser higher|Parser lower|
|---|---:|---:|---:|---:|---:|
|Sensor only|57|54|18|10|12|
|Forward|46|47|12|12|16|
|Pool|53|50|17|11|12|
|Graph|53|48|14|12|14|
|Shuffled|49|55|19|7|14|

Counts include all 12 concepts. Per-report counts may agree even when the labels differ. The archived concept-level confusion matrices pool arms. They cannot recover arm-specific precision or recall. Neither added generation control was in the audit.

## Rhythm disagreements

The audit includes 960 single-rhythm records, retains five-arm complete outputs within model, and considers at most the first qualifying assertion per report. The script gives the exact phrase matcher. Counts pool generators. The 95% intervals use 10,000 paired ECG-level percentile bootstrap draws with seed 43. Each draw retains all model outputs and arm assignments for a sampled ECG. Denominators vary with assertion frequency.

|Arm|Mismatches|Qualifying reports|Rate|95% interval|
|---|---:|---:|---:|---:|
|Sensor only|412|1,066|38.6%|34.8–42.5%|
|Forward|475|1,092|43.5%|39.6–47.4%|
|Pool|470|1,095|42.9%|39.0–46.8%|
|Graph|579|1,315|44.0%|40.3–47.7%|
|Shuffled|565|1,281|44.1%|40.3–47.9%|

Graph minus Pool was +1.1 percentage points (95% interval −0.5 to +2.7). The interval includes zero and does not establish equivalence. This code comparison misses other wording and cannot establish clinical error.

## Sensitivity to bradycardia prevalence

For each generator the numerator sums paired Graph minus Pool recall changes on records with bradycardia as their only mapped target. The denominator sums the same differences across the five-arm matched sample. A tracing with multiple targets can contribute a fractional change. This post hoc breakdown concerns the combined Graph–Pool comparison, not the isolated text contrast.

|Generator|Matched ECGs|Bradycardia-only sum|All-record sum|Share of net change|
|---|---:|---:|---:|---:|
|PULSE|789|33|41.167|80.2%|
|ECG-Instruct|783|27|30.500|88.5%|
|Llama|761|32|33.500|95.5%|
|Qwen|789|36|57.000|63.2%|

## PULSE and the unlinked prompt

The archived IP02 comparison includes all 789 eligible Shaoxing records for PULSE. The complete-case and failure-as-zero estimates agree at −18.97 percentage points (95% interval −21.86 to −15.89). See pulse_completion_check.json. The absolute Pool + Q estimate of 25.03% follows from the pooled baseline of 44.000845% and the archived difference of −18.969159 points. Differential report loss cannot explain this contrast. A technically completed report could still contain a refusal or incomplete text.

The frozen control code checks the checkpoint and precision, restores decoding settings and uses the same output limit (384 tokens for PULSE). It rejects prompts that exceed the input caps. The initial instruction attributes optional references to other patients. The candidate line then explicitly identifies an unverified reading of the query. The effect of this wording is unknown.

Individual Sel. and Pool + Q reports are absent. No output-level diagnosis, control-arm word counts or assertion totals can be inferred from the paired summaries. A follow-up should preserve raw reports, actual prompts, output token counts, stopping reasons and parser decisions. Inspect a blinded sample of 20 paired PULSE outputs for refusal, uncertainty, truncation and missed assertions before testing alternative wording.

## Recall after removing bradycardia-only records

These are original five-arm matched scores, restricted to tracings with at least one other mapped target. Tracings with bradycardia and any additional mapped target remain in the analysis. Intervals are unadjusted percentiles from 10,000 paired ECG draws per model, in the order below, using NumPy default_rng with seed 43. The comparison changes both prompt content and reference selection.

|Generator|Remaining ECGs|Pool (%)|Graph (%)|Difference (pp)|95% interval (pp)|
|---|---:|---:|---:|---:|---:|
|PULSE|446|29.41|31.24|1.83|−0.19 to 3.92|
|ECG-Instruct|446|30.12|30.90|0.78|−0.56 to 2.13|
|Llama|426|5.52|5.87|0.35|−1.88 to 2.58|
|Qwen|446|4.71|9.42|4.71|2.35 to 7.29|

The archived four-arm control summaries cannot identify which records changed. No attribution of this distribution to Graph minus Sel. is possible.

## New parser sensitivity check

The seven-target v1 rescoring includes 15,610 reports from the five main arms. It produces Graph minus Pool differences of 4.82, 3.77, 4.60 and 7.03 percentage points for PULSE, ECG-Instruct, Llama and Qwen. These come from a separate parser. See rescore_v1.csv for all five arms. The comparison with reference annotations below covers the balanced sample across both cohorts.

|Arm|Reports|TP|FP|FN|Precision (%)|Recall (%)|F1 (%)|
|---|---:|---:|---:|---:|---:|---:|---:|
|Sensor only|40|23|3|2|88.5|92.0|90.2|
|Forward|40|22|3|0|88.0|100.0|93.6|
|Pool|40|31|4|0|88.6|100.0|93.9|
|Graph|40|23|7|3|76.7|88.5|82.1|
|Shuffled|40|25|4|1|86.2|96.2|90.9|
|All|200|124|21|6|85.5|95.4|90.2|

Differences can arise from either the scoring rules or the annotation. The small arm samples and the absence of both extra controls prevent inference about bias in the association-text contrast.

## Replacement parser by arm

Precision and recall against the reference annotations for the seven targets use 40 reports per arm. Parentheses give descriptive 95% Wilson intervals, computed with arm_intervals.py. Denominators count positive assertions by the replacement parser for precision and positive reference annotations for recall. Decisions within a report can be correlated. These intervals do not establish equivalence or quantify bias in Table 2.

|Arm|Precision (%)|Recall (%)|
|---|---:|---:|
|Sensor only|88.5 (71.0–96.0)|92.0 (75.0–97.8)|
|Fwd.|88.0 (70.0–95.8)|100 (85.1–100)|
|Pool|88.6 (74.0–95.5)|100 (89.0–100)|
|Graph|76.7 (59.1–88.2)|88.5 (71.0–96.0)|
|Shuf.|86.2 (69.4–94.5)|96.2 (81.1–99.3)|
