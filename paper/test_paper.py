"""Synthetic fixtures for the two controls and their separate replay journal."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from control_prompts import BASE_PROMPT, SUFFIX, control_prompt
from count_control import choose
from generate_controls import ARMS, CAPS, SETTINGS, replay
from packets import format_prompt
from parser_v1 import extract


class Tokenizer:
    def encode(self, text, add_special_tokens=False):
        return text.split()


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.tok = Tokenizer()
        self.pool = BASE_PROMPT + "Reference 1: pool" + SUFFIX
        self.refs = "Reference 1: graph"
        self.line = (
            "Graph associations: query ECG candidate bradycardia co-occurred with "
            "reference CXR Edema in 3 training patients / 4 admissions; reference=example"
        )
        self.graph = BASE_PROMPT + self.refs + "\n" + self.line + SUFFIX
        self.example = [("test", b"synthetic-image", self.pool, self.graph)]
        cfg = SETTINGS["pulse"]
        self.runtime = dict(model_id=cfg["model"], revision=cfg["revision"], tokenizer=self.tok)

    def test_arm_compatibility_with_original_prompt_builder(self):
        cfg = dict(CAPS, finding_tokens_per_source=67, lab_tokens_per_source=40)
        case = dict(arm="bidirectional_graph", relationships=[], references=[], conflicts=[])
        graph, _ = format_prompt(case, self.tok, cfg)
        pool, _ = format_prompt(dict(case, arm="bidirectional_pool"), self.tok, cfg)
        sel, _ = control_prompt(pool, graph, self.tok, cfg, ARMS[0])
        self.assertEqual(sel, pool)
        unlinked, audit = control_prompt(pool, graph, self.tok, cfg, ARMS[1])
        self.assertEqual(audit["exposed_concepts"], [])
        self.assertIn("none exposed in the matched graph prompt.", unlinked)

    def test_selection_keeps_graph_references_and_conflicts(self):
        graph = self.graph[: -len(SUFFIX)] + "\nReference uncertainty: test" + SUFFIX
        sel, _ = control_prompt(self.pool, graph, self.tok, CAPS, ARMS[0])
        self.assertEqual(sel, BASE_PROMPT + self.refs + "\nReference uncertainty: test" + SUFFIX)

    def test_pool_candidates_are_unique_unlinked_and_sorted(self):
        graph = self.graph.replace(
            self.line,
            self.line
            + "; "
            + self.line.split(": ")[1]
            + "; query ECG candidate atrial_flutter co-occurred with reference CXR X",
        )
        result, audit = control_prompt(self.pool, graph, self.tok, CAPS, ARMS[1])
        self.assertEqual(audit["exposed_concepts"], ["atrial_flutter", "bradycardia"])
        self.assertTrue(result.startswith(self.pool[: -len(SUFFIX)] + "\nCandidate findings"))
        self.assertTrue(result.endswith("(unverified): atrial_flutter; bradycardia" + SUFFIX))
        self.assertNotIn("Edema", result)

    def test_refuse_changed_templates_and_caps(self):
        for pool, graph, cfg in [
            ("wrong", self.graph, CAPS),
            (self.pool, self.pool, CAPS),
            (self.pool, self.graph, dict(CAPS, context_tokens=1)),
            (self.pool, self.graph, dict(CAPS, relation_tokens=1)),
        ]:
            with self.assertRaises(ValueError):
                control_prompt(pool, graph, self.tok, cfg, ARMS[1])

    def test_count_control_deduplicates_and_requires_distinct_patients(self):
        def candidate(key, patient, score, concepts):
            return dict(
                id=key,
                patient_id=patient,
                bidirectional_score=score,
                findings=[dict(concept=c, polarity="present") for c in concepts],
            )

        pool = [
            candidate("a", "1", 0.020, ["A", "A", "A"]),
            candidate("b", "1", 0.020, ["A", "B"]),
            candidate("c", "2", 0.030, []),
            candidate("d", "3", 0.029, []),
        ]
        self.assertEqual(choose(pool), ["b", "c"])
        self.assertEqual(choose(list(reversed(pool))), ["b", "c"])

    def test_parser_polarity(self):
        self.assertEqual(
            extract("No atrial flutter. Possible infarct. Sinus bradycardia."), {"bradycardia"}
        )

    def test_replay_resumes_with_two_arms_and_checks_images(self):
        infer = Mock(return_value="Sinus bradycardia.")
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            self.assertEqual(
                replay(self.example, "pulse", self.runtime, out, infer, limit=1), {"ok": 1}
            )
            self.assertEqual(replay(self.example, "pulse", self.runtime, out, infer), {"ok": 2})
            self.assertEqual(infer.call_count, 2)
            rows = [json.loads(s) for s in (out / "pulse.jsonl").read_text().splitlines()]
            self.assertEqual([r["arm"] for r in rows], list(ARMS))
            self.assertTrue(all(r["output_tokens"] == 2 for r in rows))
            changed = [("test", b"different", self.pool, self.graph)]
            with self.assertRaisesRegex(ValueError, "Changed replay"):
                replay(changed, "pulse", self.runtime, out, infer)

    def test_replay_records_qc_failures_and_refuses_wrong_revision(self):
        infer = Mock(side_effect=["", "Atrial flutter."])
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                replay(self.example, "pulse", dict(self.runtime, revision="wrong"), out, infer)
            self.assertEqual(
                replay(self.example, "pulse", self.runtime, out, infer), {"ok": 1, "error": 1}
            )


if __name__ == "__main__":
    unittest.main()
