"""Optional replay of two missing control arms against a credentialed study export.

The default mode checks inputs only. The new journals are a separate experiment.
"""

import argparse
import json
import sys
import tempfile
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

from control_prompts import control_prompt

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path[:0] = [str(REPO / "experiment02"), str(REPO)]
from common import append, immutable, latest, lock, sha, signature

SETTINGS = json.loads((HERE / "generation_settings.json").read_text())
ARMS = ("graph_selection_only", "pool_query_candidates")
CAPS = {"context_tokens": 640, "relation_tokens": 120}


def pairs(model, source):
    protocol = SETTINGS[model]
    limit = protocol["max_new_tokens"]
    prefix = source.ext + f"generations/shaoxing/{model}/nonthinking_t{limit}/"
    saved = source.j(prefix + "protocol.json")
    if any(saved[k] != val for k, val in protocol.items()):
        raise ValueError("Archive protocol does not match the published settings")
    reports = {(r["query_id"], r["arm"]): r for r in source.lines(prefix + "reports.jsonl")}
    for q in sorted(q for q, ts in source.targets.items() if ts):
        pool, graph = reports[q, source.P], reports[q, source.G]
        png = source.read(
            source.ext + "audits/query_image_archive/shaoxing_v1/images/" + q + ".png"
        )
        if not (pool["sensor_sha256"] == graph["sensor_sha256"] == sha256(png).hexdigest()):
            raise ValueError("Query image mismatch")
        yield q, png, pool["prompt"], graph["prompt"]


def replay(examples, model, runtime, out, infer, limit=0):
    """Resume only matching prompts and images. Preserve errors for coverage analysis."""
    from sensor_candidate_generation import re_search_instruction

    cfg = SETTINGS[model]
    if runtime["revision"] != cfg["revision"] or runtime["model_id"] != cfg["model"]:
        raise ValueError("Unexpected checkpoint")
    token_limit = cfg["max_new_tokens"]
    tok = runtime["tokenizer"]
    journal = out / (model + ".jsonl")
    protocol = dict(
        settings=cfg,
        caps=CAPS,
        arms=list(ARMS),
        code={
            p.name: sha(p)
            for p in [
                Path(__file__),
                HERE / "control_prompts.py",
                HERE / "study_archive.py",
                REPO / "experiment02/generation.py",
                REPO / "ecg_external_generation.py",
                REPO / "sensor_candidate_generation.py",
                REPO / "general_ecg_generators.py",
                REPO / "qwen38_generation_v2.py",
            ]
        },
    )
    run_id = signature(protocol)
    with lock(out / (model + ".lock")), tempfile.TemporaryDirectory(dir=out) as folder:
        immutable(out / (model + ".protocol.json"), protocol)
        done = latest(journal, repair=True)
        if any(r["protocol_signature"] != run_id for r in done.values()):
            raise ValueError("Prior run differs")
        image = Path(folder) / "query.png"
        new = 0
        seen = set()
        for q, png, pool, graph in examples:
            digest = sha256(png).hexdigest()
            image.write_bytes(png)
            for arm in ARMS:
                prompt, audit = control_prompt(pool, graph, tok, CAPS, arm)
                key = q, arm
                if key in seen:
                    raise ValueError("Duplicate query")
                seen.add(key)
                row = dict(
                    query_id=q,
                    arm=arm,
                    model_key=model,
                    sensor_sha256=digest,
                    prompt=prompt,
                    prompt_sha256=signature(prompt),
                    evidence_audit=audit,
                    protocol_signature=run_id,
                )
                if key in done:
                    if any(done[key].get(k) != v for k, v in row.items()):
                        raise ValueError("Changed replay inputs. Start a separate experiment.")
                    continue
                if limit and new >= limit:
                    return Counter(r["status"] for r in done.values())
                try:
                    text = infer(runtime, str(image), prompt, token_limit)
                    ids = tok.encode(text, add_special_tokens=False)
                    grams = Counter(tuple(ids[i : i + 8]) for i in range(len(ids) - 7))
                    if (
                        not text.strip()
                        or re_search_instruction(text)
                        or max(grams.values(), default=0) > 8
                    ):
                        raise ValueError("Empty, echoed or repetitive output")
                    row.update(
                        status="ok",
                        text=text,
                        response_sha256=signature(text),
                        output_tokens=len(ids),
                    )
                except ValueError as exc:
                    row.update(status="error", error_type=type(exc).__name__, error=str(exc))
                append(journal, row)
                done[key] = row
                new += 1
        if set(done) != seen:
            raise ValueError("Unexpected journal keys")
        return Counter(r["status"] for r in done.values())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("model", choices=SETTINGS)
    cli.add_argument(
        "--checkpoint", type=Path, help="Local pinned snapshot. Omit for input checks only."
    )
    cli.add_argument("--output", type=Path)
    cli.add_argument("--pulse-repo", type=Path)
    cli.add_argument(
        "--max-new", type=int, default=4, help="New reports per invocation. Use 0 for all."
    )
    args = cli.parse_args()
    if bool(args.checkpoint) != bool(args.output) or args.max_new < 0:
        cli.error("Supply --checkpoint and --output together and a nonnegative report limit.")
    import study_archive as source

    examples = pairs(args.model, source)
    if not args.checkpoint:
        print(sum(1 for _ in examples), "verified paired images. No tokenizer or model loaded.")
        return
    from generation import load_generator

    from ecg_external_generation import configure_decoding, infer

    out = source.private_path(args.output)
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    cfg = SETTINGS[args.model]
    for lib, expected in cfg["libraries"].items():
        if version(lib) != expected:
            raise RuntimeError(f"Expected {lib}=={expected} in this generator environment")
    runtime = load_generator(
        {"project_root": str(REPO)},
        args.model,
        args.checkpoint,
        enable_thinking=cfg["enable_thinking"],
        load_in_4bit=cfg["load_in_4bit"],
        pulse_repo=args.pulse_repo,
    )
    decoding = configure_decoding(
        runtime["model"].generation_config, cfg["decoding"], runtime["family"]
    )
    if json.loads(json.dumps(decoding.to_dict())) != cfg["decoding"]:
        raise ValueError("Decoding settings differ from the archived protocol")
    runtime["model"].generation_config = decoding
    if args.model == "qwen38":
        from qwen38_generation_v2 import infer

        runtime["diagnostic_dir"] = out / "qwen_diagnostics"
        runtime["diagnostic_dir"].mkdir(exist_ok=True)
    counts = replay(examples, args.model, runtime, out, infer, args.max_new)
    print(dict(counts), "of 1578 expected reports")
    if counts["error"]:
        raise SystemExit("Some attempts failed. Inspect the private journal before scoring.")


if __name__ == "__main__":
    main()
