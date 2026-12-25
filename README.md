# Prompt Content and Reference Selection in Knowledge Graph–Augmented ECG Reporting

[Study results](paper/RESULTS.md) · [Reproduction guide](paper/README.md) · [Notebook run order](docs/RUN_ORDER.md) · [Data and environments](docs/DATA_AND_ENVIRONMENTS.md)

Research code for the SIGIR 2027 short-paper manuscript. The study compares seven experimental arms across four frozen ECG report generators.

## Abstract

Electrocardiograms (ECGs) and chest radiographs (CXRs) from the same admission show which findings recur together. When these associations guide ECG reporting, recall gains may reflect better retrieval or extra query information in the prompt. We combined forward and reverse similarity ranks to retrieve CXRs through admission-linked ECG–CXR pairs. A knowledge graph reranked CXRs and linked findings that PULSE-7B extracted from the query ECG to findings on selected CXRs. Four frozen generators each reported on 768–789 matched external ECGs. Controls included shuffled labels, graph-selected references without association text and unlinked query findings with graph-free retrieval. In archived paired summaries, reranking alone changed recall by −0.85 to +1.02 percentage points relative to bidirectional retrieval. All 95% intervals included zero. Adding association text to fixed references raised recall by 3.55–6.22 points. Unlinked findings changed recall by −18.97 to +16.88 points and shuffling by at most 0.70 points. Bradycardia-only ECGs accounted for 63–96% of the combined gain from reranking and text. Among the remaining ECGs, only Qwen’s unadjusted interval excluded zero. The gains point to prompt content, but the value of specific links remains unclear. Evaluations should hold query information constant and report recall by diagnosis.

## Multimodal retrieval and report generation

![An ECG query retrieves admission-linked reference images. A knowledge graph contributes to both reference ranking and the text presented to four generators. The lower panel shows how co-occurrence counts define eligible links.](paper/workflow.png)

## What the controls show

On 768–789 matched external ECGs per generator, the archived four-arm comparisons show that **adding the association line to fixed references increased measured recall by 3.55–6.22 percentage points**. Changing the selection alone had a smaller, inconsistent effect. The line includes a machine reading of the query, so this comparison cannot isolate the value of individual ECG–CXR links.

| Comparison | What changes | Recall difference across four generators |
| --- | --- | ---: |
| Sel. − Pool | Reference selection with no association line | −0.85 to +1.02 pp |
| Graph − Sel. | Association text with the selected references fixed | +3.55 to +6.22 pp |
| Pool + Q − Pool | Unlinked query findings with Pool references fixed | −18.97 to +16.88 pp |
| Graph − Shuf. | Assignment of concept labels in the five-arm experiment | −0.57 to +0.70 pp |

**Case mix matters.** In the separate five-arm comparison, ECGs with bradycardia as their only mapped diagnosis accounted for 63–96% of the net Graph minus Pool gain. Once these ECGs were excluded, only Qwen's unadjusted 95% interval excluded zero. Under the replacement parser, image-only macro recall exceeded all retrieval arms for both ECG-tuned generators. [Full tables and intervals](paper/RESULTS.md) · [Parser and rhythm audits](paper/audit_results.md)

## Run the public checks

With Python 3.11, 3.12 or 3.14, run these commands from the repository root. The first check only needs NumPy. It verifies graph permutations, the frozen parser checksum, concept-level arithmetic, the bradycardia breakdown and all 16 archived Table 2 entries.

```bash
python3 -m venv .venv-cpu
source .venv-cpu/bin/activate
python -m pip install 'numpy>=1.26,<3'
python paper/verify.py
```

To run the complete CPU checks, including the original notebook and synthetic fixture tests, use the same environment.

```bash
python -m pip install -r requirements-cpu.txt
python tools/check_release.py
python tools/run_cpu_tests.py
python -m unittest discover -s paper -p 'test_*.py' -v
```

**Reproduction limits.** The original parser and individual reports for Sel. and Pool + Q were not retained. Table 2 can be reconstructed from its paired summaries, but independent rescoring requires recovered or newly generated reports. The seven-target replacement parser is a sensitivity analysis. The [parser audit](paper/audit_results.md) records a discrepancy in the annotation provenance. See [what can be reproduced](docs/REPRODUCIBILITY.md).

## Experimental arms

An ECG retrieves up to three reference admissions using HuBERT-ECG. Their CXRs retrieve candidate studies by RAD-DINO similarity. Reverse search asks whether a candidate leads back to ECGs similar to the query. Reciprocal rank fusion combines these searches. The graph adds a third rank for supported candidates. All retrieval arms share anchor findings and available laboratory percentiles.

| Arm | Code key | Evidence beyond the query ECG image |
| --- | --- | --- |
| Sensor only | `sensor_only` | None |
| Fwd. | `forward_pool` | Forward-selected references |
| Pool | `bidirectional_pool` | References selected by forward and reverse ranks |
| Graph | `bidirectional_graph` | Graph-selected references with linked ECG and CXR findings and counts |
| Shuf. | `bidirectional_shuffled_graph` | Same procedure after permuting labels within modality and polarity |
| Sel. | `graph_selection_only` | Graph-selected references with the association line removed |
| Pool + Q | `pool_query_candidates` | Pool references and an unlinked list of query concepts visible in Graph after token limits |

The first five arms belong to the original workflow. The last two are matched controls. Ranking by finding count is a retrieval-only diagnostic. It has no generated-report arm. Graph and Pool + Q differ in wording, references and links.

The graph has 56 nodes and 836 observed edges. Of 156 possible links between 12 present ECG and 13 present CXR concepts, 101 have support from at least two distinct patients. Seed 43 retained 67 of these links and changed the selected pair for 564 of 1,000 external queries. It was the only shuffle used for generation and perturbed ranks less than the 20-seed average. See [permutation results](paper/permutations.csv).

## Reproduce the study

- **Explore the paper without patient data.** Start with the [analysis guide](paper/README.md), [graph edges](paper/s3_graph_edges_2026-11-04.csv), [prompt comparison](paper/prompt_comparison.txt) and [recorded generator settings](paper/generation_settings.json).
- **Build a new five-arm run.** Follow the [notebook guide](docs/RUN_ORDER.md). Keep the root helpers and [Experiment 02](experiment02/) together. Root notebooks prepare the banks and external cohort. BR notebooks handle retrieval, leakage checks, prompt construction, generation and evaluation.
- **Analyze an authorized study archive.** The [archive workflow](paper/README.md#authorized-archive-workflow) covers matched scoring, reconstruction of the two controls and the optional CUDA replay. Store all private inputs and journals outside this repository.

The retrieval study includes 750 internal validation ECGs and 1,000 external ECGs from the PhysioNet arrhythmia release. Of the external records, 789 had at least one of seven mapped targets. The four frozen generators were PULSE-7B, ECG-Instruct, Llama-3.2-11B-Vision-Instruct and Qwen3.8-27B. PULSE-7B also extracted the query findings in a separate pass. A retrieved observation belongs to another patient. Diagnosis recall alone cannot establish clinical accuracy.

## Data, attribution and licensing

For software citation, use [CITATION.cff](CITATION.cff) and record the exact commit. Publication details for the current manuscript are pending.

Obtain Symile-MIMIC, MIMIC-CXR and the external ECGs through their [original sources](docs/REFERENCES.md) under the applicable access terms. This repository contains code, aggregate statistics and a schematic. It excludes patient-level data, generated reports, completed annotations, credentials and checkpoint weights.

The [MIT license](LICENSE) covers the original project code. Data, model weights, third-party software and figures retain their respective rights. This is research software. It has not been validated for clinical use.
