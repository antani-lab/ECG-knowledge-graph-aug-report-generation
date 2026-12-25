# Validation scope

The local checks used a clean Python 3.14 CPU environment. Run them from the repository root with the [CPU dependencies](../requirements-cpu.txt). The CI workflow runs these public checks without private data.

| Command | Local result |
| --- | --- |
| `python tools/check_release.py` | Parsed 67 Python files, validated 34 notebooks and compiled 113 cells. No flagged outputs, credentials or patient-level artifacts. |
| `python tools/run_cpu_tests.py` | 35 passed. The optional FAISS comparison was skipped. |
| `python -m unittest discover -s paper -p 'test_*.py' -v` | Eight tests passed for prompt composition, token limits, the finding-count control, parser polarity, replay identity, resume and output checks. |
| `python paper/verify.py` | Checked the parser digest, 20 graph shuffles, Table 1 arithmetic, Table 2 summary formatting and Holm correction, and the four bradycardia decompositions. |

## Separate archive checks

The authorized analysis ZIP was used outside Git. The rescored five-arm tables, concept counts, Table 1B report counts, bradycardia exclusion estimates, historical concept bounds and parser audit matched the aggregate exports. The 20 retrieval permutations agreed within rounding. The count control matched Graph on 531 of 1,000 external queries. The rhythm audit reproduced 470 mismatches in 1,095 qualifying Pool assertions and 579 in 1,315 Graph assertions.

The control input check verified 789 image pairs per generator and reconstructed 6,312 prompts. These were compared to an earlier reconstruction, not the unavailable original control journals. The archived Table 2 estimates cannot be independently rescored. The optional control driver was tested using mocked inference and an image-only preflight. Checkpoint loading, real tokenizer budgets, GPU output, upstream feature generation and independent human annotation remain unverified. Local tests do not establish remote CI status or clinical validity.
