import io
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from study_archive import (
    G,
    H,
    P,
    arms,
    dx,
    ext,
    j,
    lines,
    ns,
    read,
    rh,
    rows,
    targets,
    w,
)

nodes = rows("manuscript/finalized/s3_graph_nodes_2026-11-04.csv")
edges = rows("manuscript/finalized/s3_graph_edges_2026-11-04.csv")
groups = defaultdict(list)
for i, x in enumerate(nodes):
    groups[x["modality"], x["polarity"]].append(i)
rng = np.random.default_rng(43)
perm = {i: k for g in groups.values() for i, k in zip(g, rng.permutation(g))}


def pairs(m):
    return {
        (nodes[m[int(e["target"])]]["concept"], nodes[m[int(e["source"])]]["concept"]): int(
            e["patient_count"]
        )
        for e in edges
        if e["retrieval_eligible"] == "True"
    }


orig = pairs(list(range(56)))
sh = pairs(perm)
print({k: len(v) for k, v in groups.items()}, len(orig), len(orig.keys() & sh.keys()))

import math

queries = []
for n in ns:
    if not n.startswith(ext + "retrieval/"):
        continue
    x = j(n)
    q = x["query_id"]
    sel = x["selected"]
    cs = sorted(x["candidates"], key=lambda c: c["id"])

    def pos(a):
        return tuple(sorted(set((f["concept"] for f in a if f["polarity"] == "present"))))

    queries.append(
        (
            q,
            pos(x["query_findings"]),
            [(c["id"], c["patient_id"], pos(c["findings"]), c["bidirectional_score"]) for c in cs],
            sel,
        )
    )


def ranks(pool, score):
    ranked = sorted(
        ((-score[f][0], -score[f][1], i) for i, (_, _, f, _) in enumerate(pool) if score[f][0])
    )
    v = np.full(len(pool), (len(pool) + len(ranked) + 1) / 2)
    for k, (_, _, i) in enumerate(ranked, 1):
        v[i] = k
    return (v, len(ranked))


def metrics(seed):
    rng = np.random.default_rng(seed)
    m = pairs({i: k for g in groups.values() for i, k in zip(g, rng.permutation(g))})
    cors = []
    changed = 0
    cov = []
    cache = {}
    for q, ec, pool, sel in queries:
        vv = []
        for idx, graph in enumerate([orig, m]):
            scores = cache.setdefault((idx, ec), {})
            for _, _, f, _ in pool:
                if f not in scores:
                    weights = [math.log1p(graph[e, t]) for e in ec for t in f if (e, t) in graph]
                    scores[f] = (len(weights), sum(weights))
            v, k = ranks(pool, scores)
            vv.append(v - v.mean())
        a, b = vv
        den = (a @ a * b @ b) ** 0.5
        if den:
            cors.append(a @ b / den)
        order = sorted(
            range(len(pool)), key=lambda i: -pool[i][3] - (1 / (60 + v[i]) if v[i] <= k else 0)
        )
        selected = []
        patients = set()
        findings = set()
        for i in order:
            rid, pat, f, _ = pool[i]
            if pat in patients:
                continue
            selected.append(rid)
            patients.add(pat)
            findings.update(f)
            if len(selected) == 2:
                break
        if seed == 43:
            assert selected == sel[H]
        changed += set(selected) != set(sel[G])
        if targets[q]:
            cov.append(
                sum((any(((t, f) in orig for f in findings)) for t in targets[q])) / len(targets[q])
            )
    return [len(orig.keys() & m.keys()), changed, np.median(cors), np.mean(cov) * 100, len(cors)]


res = np.array([metrics(k) for k in range(43, 63)])
print(res[0], res.mean(0), res.min(0), res.max(0))
np.savetxt(w / "rep.txt", res)
from PIL import Image

edges_y = [731, 850, 968, 1086, 1205, 1323]
flat = {}
for n in ns:
    if not n.startswith(ext + "audits/query_image_archive/") or not n.endswith(".png"):
        continue
    a = np.array(Image.open(io.BytesIO(read(n))).convert("L"))
    assert a.shape == (1500, 1800)
    flagged = []
    for i, y in enumerate(edges_y):
        band = a[y + 4 : y + 85, 110:1730] < 180
        ys = np.flatnonzero(band.any(1))
        if len(ys) and np.ptp(ys) <= 3 and (band.any(0).mean() > 0.95):
            flagged.append(i + 1)
    flat[Path(n).stem] = flagged
print(len(flat), Counter((tuple(x) for x in flat.values())))
assert set(flat) == set(targets)
same = {q for q, ec, pool, sel in queries if sel[G] == sel[P]}
print("same", len(same), sum((bool(targets[q]) for q in same)))
print("flat", sum((bool(x) for x in flat.values())))
print("mapped", Counter((len(t) for t in targets.values())))
allrates = defaultdict(Counter)
for m in ["pulse", "llama_ecg", "llama_base", "qwen38"]:
    data = {
        (r["query_id"], r["arm"]): r
        for r in rows("outputs/text_quality/diagnosis_recovery_v1/" + m + "/per_report.csv")
        if r["recall"] != ""
    }
    qs = sorted((q for q in targets if all(((q, k) in data for k in arms))))
    print(m, len(qs), "same", len(same & set(qs)))
    ct = Counter((t for q in qs for t in targets[q]))
    assert len(ct) == 7
    print(ct)
    for k in arms:
        limits = [0.0, 0.0]
        for q in qs:
            hits = int(data[q, k]["tp"])
            ts = targets[q]
            assert len(ts) == int(data[q, k]["reference_positive_labels"])
            weights = sorted((100 / 7 / ct[t] for t in ts))
            limits[0] += sum(weights[:hits])
            limits[1] += sum(weights[::-1][:hits])
        print("%.2f–%.2f" % tuple(limits), end=" ")
    print()
    sub = [q for q in qs if not flat[q]]
    print(
        "screen",
        len(sub),
        np.mean([float(data[q, G]["recall"]) - float(data[q, P]["recall"]) for q in sub]) * 100,
    )
    reports = {
        (x["query_id"], x["arm"]): x
        for x in lines(
            next(
                (
                    n
                    for n in ns
                    if n.startswith(ext + "generations/shaoxing/" + m + "/")
                    and n.endswith("reports.jsonl")
                    and (not (m == "llama_base" and "t384" in n))
                )
            )
        )
    }
    clean = lambda s: "\n".join(
        (l for l in s.splitlines() if not l.startswith("Graph associations:"))
    )
    sub = [
        q
        for q in qs
        if q in same and clean(reports[q, G]["prompt"]) == clean(reports[q, P]["prompt"])
    ]
    print("attr", len(sub), sum(("query ECG candidate " in reports[q, G]["prompt"] for q in sub)))
    rg = re.compile(
        "^(?:(?:the )?(?:electrocardiogram(?: \\(ecg\\))?|ecg) (?:reveals|shows|demonstrates) |rhythm: *)?(?:an? )?(?:sinus )?(atrial fibrillation|atrial flutter|bradycardia|tachycardia)\\b",
        re.I,
    )
    for k in arms:
        hits = []
        for q, codes in dx.items():
            if len(codes & rh) != 1 or not all(
                (reports.get((q, a), {}).get("status") == "ok" for a in arms)
            ):
                continue
            for line in reports[q, k]["text"].splitlines():
                match = rg.match(line.strip(" -*#\t").replace("*", ""))
                if match:
                    hits.append(match[1].lower().replace(" ", "_") in targets[q])
                    break
        print((sum(hits), len(hits)), end=" ")
        allrates[k].update(hits)
    print()
print(allrates)
