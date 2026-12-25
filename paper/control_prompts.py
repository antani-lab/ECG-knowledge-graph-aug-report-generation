import re

BASE_PROMPT = "Describe the query 12-lead ECG image in a concise clinical-style English ECG report. State supported findings, pertinent negatives and uncertainty. The ECG is amplitude-normalized; do not infer absolute voltage or amplitude-based diagnoses. Do not invent measurements, patient history, differential diagnoses or management instructions. All optional ECG, CXR and laboratory references belong to OTHER PATIENTS. Their observations and graph associations are analogies, never findings established for the query patient. A graph edge is training-admission co-occurrence, not causality.\n"
SUFFIX = "\nFinal ECG report:\n"
ASSOCIATIONS = "Graph associations: "
CANDIDATES = "Candidate findings proposed for the query ECG by an ECG model (unverified): "


def concepts(prompt):
    return sorted(set(re.findall(r"query ECG candidate ([A-Za-z0-9_]+) co-occurred", prompt)))


def compose(pool, graph, arm):
    """Construct a control from the actual post-budget reference text."""
    for prompt in (pool, graph):
        if not prompt.startswith(BASE_PROMPT) or not prompt.endswith(SUFFIX):
            raise ValueError("Unexpected historical prompt template")
    pool_lines = pool[len(BASE_PROMPT) : -len(SUFFIX)].splitlines()
    graph_lines = graph[len(BASE_PROMPT) : -len(SUFFIX)].splitlines()
    relations = [line for line in graph_lines if line.startswith(ASSOCIATIONS)]
    if len(relations) != 1 or any(line.startswith(ASSOCIATIONS) for line in pool_lines):
        raise ValueError("Expected exactly one association line in Graph and none in Pool")
    exposed = concepts(relations[0])
    if arm == "pool_query_candidates":
        line = CANDIDATES + (
            "; ".join(exposed) if exposed else "none exposed in the matched graph prompt."
        )
        return pool[: -len(SUFFIX)] + "\n" + line + SUFFIX, exposed, line
    if arm == "graph_selection_only":
        refs = [line for line in graph_lines if not line.startswith(ASSOCIATIONS)]
        context = "\n".join(refs) or "Other-patient references: none."
        return BASE_PROMPT + context + SUFFIX, exposed, None
    raise ValueError("Unknown control arm")


def control_prompt(pool, graph, tokenizer, cfg, arm):
    """Fail instead of silently dropping evidence or query concepts to fit a cap."""
    prompt, exposed, line = compose(pool, graph, arm)
    if line and len(tokenizer.encode(line, add_special_tokens=False)) > cfg["relation_tokens"]:
        raise ValueError("Candidate line exceeds frozen relation cap")
    context = prompt[len(BASE_PROMPT) : -len(SUFFIX)]
    n = len(tokenizer.encode(context, add_special_tokens=False))
    if n > cfg["context_tokens"]:
        raise ValueError("Control exceeds frozen context cap")
    return prompt, dict(
        exposed_concepts=exposed, context_tokens=n, relation_cap=cfg["relation_tokens"]
    )
