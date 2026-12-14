"""Evaluate the road classifier.

Two views of the same model:
- a stratified 25% hold-out (random_state=42): per-class table and confusion matrix;
- stratified 5-fold cross-validation over all rows: the gated number. With ~50
  blocked rows a single hold-out swings by +-0.06 F1 between seeds, so the
  5-fold score is the steadier estimate.

Usage: python -m ml.evaluate  (prints JSON)"""

import csv
import json

from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split

from .train_road_model import CSV_PATH, load_rows, make_pipeline


def evaluate(csv_path=CSV_PATH):
    x, y = load_rows(csv_path)
    xtr, xte, ytr, yte = train_test_split(x, y, test_size=0.25, stratify=y, random_state=42)
    pred = make_pipeline().fit(xtr, ytr).predict(xte)
    rep = classification_report(yte, pred, output_dict=True, zero_division=0)
    labels = sorted(set(y))
    cv_pred = cross_val_predict(make_pipeline(), x, y, cv=StratifiedKFold(5, shuffle=True, random_state=42))
    with open(csv_path, encoding="utf-8") as f:
        n_reviewed = sum(1 for r in csv.DictReader(f) if r["reviewed"] == "1")
    return {
        "per_class": {k: {m: round(rep[k][m], 3) for m in ("precision", "recall", "f1-score", "support")}
                      for k in labels},
        "macro_f1": round(rep["macro avg"]["f1-score"], 3),
        "blocked_f1": round(rep["blocked"]["f1-score"], 3),
        "accuracy": round(rep["accuracy"], 3),
        "cv_blocked_f1": round(float(f1_score(y, cv_pred, labels=["blocked"], average=None)[0]), 3),
        "cv_macro_f1": round(float(f1_score(y, cv_pred, average="macro")), 3),
        "labels": labels,
        "confusion": confusion_matrix(yte, pred, labels=labels).tolist(),
        "n_rows": len(y),
        "n_test": len(yte),
        "n_reviewed": n_reviewed,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
