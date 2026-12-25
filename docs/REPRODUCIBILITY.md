# Release scope and reproducibility status

This release packages the supplied local source tree. It is not a complete archival reproduction of every Biowulf runtime or a claim that every notebook has been executed on a clean machine.

## Current manuscript

The [paper directory](../paper/README.md) contains the study graph, published protocol settings, prompt templates, summary tables, parser sensitivity analysis and scripts. The [results](../paper/RESULTS.md) distinguish five-arm per-tracing scores, replacement-parser macro recall and four-arm summary comparisons. The original extractor and the individual Sel. and Pool + Q reports are missing. Regenerated controls require separate checks of the pinned environments and do not restore the historical parser.

A restricted analysis ZIP is required for record-level work. The public verification script uses aggregate inputs only. The linked figure is a schematic. No patient-level examples are distributed.

## Original study pipeline

Original upstream feature-bank production code, protected data, checkpoints, immutable run artifacts, full historical environment lockfiles and patient-level analysis outputs are not included. Root 00c consumes pre-existing feature arrays. Real reproduction requires those independently obtained inputs and matching provenance.

## Public-copy changes

- Cleared every notebook execution count/output, rich-output attachment and local notebook metadata.
- Replaced author-specific filesystem prefixes with explicit `/path/to/...` placeholders. Original study files were not modified.
- Updated BR04B's public entry point to invoke the existing verified image-archive wrapper for Shaoxing, matching the external workflow described in the study.
- Set the public BR04B and BR05A external base-Llama routing to the 1,024-token analysis run. Internal base-Llama remains 384.
- Added README, MIT license, environment/data notes, validation tools and source hashes.

Historical hashes for the retained baseline files are in `source_manifest.json` at revision `a278aaf`. They describe the baseline only. Keep original signed run artifacts separate from this release.

## Validation scope

`tools/check_release.py` validates notebook structure, compiles code cells/Python source without model execution, checks for notebook outputs and common credential patterns, and enforces exclusion of patient-data formats. `tools/run_cpu_tests.py` runs Experiment 02 tests with artificial fixtures and mocked model inference. Optional FAISS checks can skip when FAISS is unavailable. These checks do not establish clinical validity or independence of training data. See the [parser audit](../paper/audit_results.md) for annotation provenance.
