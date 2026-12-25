# Analysis and replication guide

[Results](RESULTS.md) · [Audit details](audit_results.md) · [Experimental arms](../README.md#experimental-arms) · [Generator settings](generation_settings.json)

## Public checks

Run from the repository root with NumPy installed. No model, external data or network connection is needed.

```bash
python paper/verify.py
python paper/arm_intervals.py
python -m unittest discover -s paper -p 'test_*.py' -v
```

The verifier checks the frozen parser digest, reruns the eligible-edge shuffle for seeds 43–62, rebuilds macro recall from concept counts, checks the net-gain decomposition and reconstructs Table 2 in a temporary directory. It compares the resulting tables with [RESULTS.md](RESULTS.md). Maintainers can regenerate that file with `python paper/verify.py --write` after checking inputs. The public package cannot recompute query-level retrieval or confidence intervals from raw reports.

| Manuscript component | Public files | Interpretation |
| --- | --- | --- |
| Sections 2.2–2.3 | [Concepts](s3_graph_concepts_2026-11-04.csv), [nodes](s3_graph_nodes_2026-11-04.csv), [edges](s3_graph_edges_2026-11-04.csv), [permutations](permutations.csv) | Training co-occurrences and 20 retrieval shuffles. Seed 43 alone was used for generation. |
| Section 2.4 | [Five original templates](s4_prompt_templates_2026-11-04.txt), [two controls](control_prompts.py), [wording](prompt_comparison.txt) | Sel. removes the association line. Pool + Q uses only concepts present after Graph truncation. |
| Table 1A1 and 1B | [Matched recall](rescore_v1.csv), [assertions and words](report_counts.csv) | Original per-tracing recall and broader assertion vocabulary. |
| Table 1A2 | [Parser](parser_v1.py), [checksum](parser_v1.sha256), [concept counts](concepts_v1.csv), [target mapping](snomed_mapping.json) | Seven-target macro recall under a replacement parser. Original per-concept results are [bounded](concept_recall.csv). |
| Table 2 | [Paired summaries](matched_controls.json), [printed estimates](table2_from_summaries.csv), [completion check](pulse_completion_check.json) | The archive has six contrasts per model. Table 2 selects four and checks their Holm adjustments. Means and limits in JSON are proportions. Table values are percentage points. The 16 intervals are unadjusted. Holm adjustment is within a contrast across four models. |
| Section 4.3 | [Bradycardia exclusion](bradycardia_exclusion.csv) | Paired five-arm Graph minus Pool. The control summaries cannot identify diagnosis-specific effects. |
| Section 4.4 | [Historical concept counts](parser_by_concept.json), [replacement parser by arm](parser_v1_vs_ai.csv), [rhythm and annotation results](audit_results.md) | The parser audit measures agreement on report text. |

## Authorized archive workflow

Only the research team or other authorized holders of the structured study export can use the commands below. The export is separate from the source datasets and is not distributed here. For new data preparation and model runs, use the [notebook run order](../docs/RUN_ORDER.md).

Use a private working directory outside Git containing `manuscript_analysis_archive_2026-11-10.zip` or a local symlink to it. The scripts read ZIP members in place. Use a new working directory for each run because aggregate outputs reuse filenames. Set `PAPER` before changing directories. Python 3.12, NumPy and Pillow suffice for these CPU analyses. Leave assertions enabled.

```bash
export PAPER="$PWD/paper"
cd /path/to/private/analysis
umask 077
python "$PAPER/analysis.py"
python "$PAPER/count_control.py"
python "$PAPER/report_counts.py"
python "$PAPER/rescore.py"
python "$PAPER/concept_recall.py"
python "$PAPER/bradycardia_contribution.py"
python "$PAPER/rhythm_audit.py"
python "$PAPER/parser_audit.py"
python "$PAPER/reconstruct_inputs.py"
```

- `analysis.py` writes `rep.txt` in seed order with the columns of `permutations.csv` except seed. It also screens rendered images, computes original macro bounds and checks the recorded shuffle. The screen cannot verify the source waveforms.
- `count_control.py` adds a reciprocal rank based on distinct present CXR findings. It matches Graph on 531 of 1,000 unordered pairs. Mean distinct findings per pair were 1.92 for Fwd., 1.86 for Pool, 3.25 for Graph, 3.22 for Shuf. and 3.30 for this control.
- `report_counts.py` joins historical count audits to complete five-arm records. `rescore.py` freezes the parser by checksum and scores 15,610 reports. The two scripts count different sets of assertions.
- `bradycardia_contribution.py` keeps records with any other mapped target. It uses 10,000 paired bootstrap draws per generator. The rhythm audit resamples whole ECGs across generators and arms.
- `reconstruct_inputs.py` checks 6,312 potential control inputs against the paired image hashes. It does not run models or check tokenizer limits. The original control journals are unavailable for comparison.

## Optional control generation

For a new BR04B run, pass each generator's matched, post-budget Pool and Graph prompt strings to `control_prompts.control_prompt(pool, graph, tokenizer, cfg, arm)`. Use the validated query image and the original tokenizer. Keep the main five-arm runs unchanged. The control keys are `graph_selection_only` and `pool_query_candidates`. An over-budget control fails instead of silently dropping content.

For the historical archive, the following optional driver uses the existing Experiment 02 model adapters and private PNGs. First check all four protocols and image pairs from the private working directory. This stage does not load checkpoints.

```bash
python "$PAPER/reconstruct_inputs.py" --private-output inputs
for model in pulse llama_ecg llama_base qwen38; do
    python "$PAPER/generate_controls.py" "$model"
done
```

For actual inference, use the [separate CUDA environments](../docs/DATA_AND_ENVIRONMENTS.md) and local immutable snapshots matching [generation_settings.json](generation_settings.json). An example four-report pilot for PULSE follows.

```bash
python "$PAPER/generate_controls.py" pulse --checkpoint /path/to/pinned/snapshot \
    --pulse-repo /path/to/PULSE --output journals --max-new 4
```

Review pilot outputs privately. Resume with the same arguments and `--max-new 0` for the remaining reports. Repeat for the other three model keys in their respective environments, omitting `--pulse-repo`. The driver checks checkpoint identity, decoding parameters and recorded library versions. It applies the 640-token context and 120-token association limits. Each model writes its own protocol and private journal, with 1,578 expected attempts. Changed inputs stop resumption. Failed attempts remain in the journal. Use a separate directory for a new protocol. This is a new replay implementation, tested with simulated inference only.

After all four runs, return to the CPU environment and use a new destination.

```bash
python "$PAPER/rescore_controls.py" journals inputs rescored
```

The scorer pairs the two new controls with the saved Pool and Graph reports, checks input correspondence, and scores all four arms with the replacement parser. It writes matched results, per-concept evidence and a small PULSE inspection set for private use. These estimates are a new sensitivity analysis. They cannot recover the original parser or prove historical equivalence.

## Parser audit

The [annotation rules](annotation_rules.txt) define positive mentions. The [audit results](audit_results.md) report agreement by arm and explain the discrepancy in the annotation records.
