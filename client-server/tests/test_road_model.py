import csv
import os
import unittest

ML = os.path.join(os.path.dirname(__file__), "..", "ml")
CSV = os.path.join(ML, "road_sentences.csv")
LABELS = {"blocked", "one_way", "resumed", "irrelevant"}


class DatasetTests(unittest.TestCase):
    def test_dataset_has_all_classes_and_200_rows(self):
        with open(CSV, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertGreaterEqual(len(rows), 200)
        self.assertEqual({r["label"] for r in rows}, LABELS)
        self.assertGreaterEqual(len({r["source_url"] for r in rows}), 12)
        for r in rows:
            self.assertIn(r["labeled_by"], {"draft", "human"})
            self.assertIn(r["reviewed"], {"0", "1"})


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from ml.train_road_model import load_model
        cls.model = load_model()

    def test_model_predicts_obvious_cases(self):
        cases = {
            "The Prithvi Highway is completely blocked at Krishnabhir.": "blocked",
            "Traffic has resumed along the BP Highway.": "resumed",
            "The prime minister met the delegation.": "irrelevant",
            "The Beni-Jomsom road is operating one-way after a landslide.": "one_way",
        }
        got = dict(zip(cases, self.model.predict(list(cases))))
        self.assertEqual(got, cases)

    def test_predict_proba_rows_sum_to_one(self):
        p = self.model.predict_proba(["Landslide blocks the Araniko Highway at Kodari."])
        self.assertAlmostEqual(float(p.sum()), 1.0, places=6)


class EvaluateTests(unittest.TestCase):
    def test_evaluate_reports_blocked_f1(self):
        from ml.evaluate import evaluate
        r = evaluate(CSV)
        self.assertEqual(set(r["per_class"]), LABELS)
        self.assertGreaterEqual(r["cv_blocked_f1"], 0.80)
        self.assertIn("blocked_f1", r)
        self.assertGreaterEqual(r["n_rows"], 200)
