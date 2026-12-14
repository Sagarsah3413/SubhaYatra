"""Train the road-status sentence classifier.

Labels: blocked / one_way / resumed / irrelevant. Features: word 1-2-gram TF-IDF
(captures "completely blocked", "one-way basis") joined with char 3-5-gram TF-IDF
(robust to place-name spelling variants such as Muglin/Mugling, Arniko/Araniko).
Classifier: LogisticRegression with balanced class weights, so the small
one_way/resumed classes are not drowned by irrelevant sentences.

Usage: python -m ml.train_road_model  (from client-server/) -> ml/road_model.joblib"""

import csv
import os

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "road_sentences.csv")
MODEL_PATH = os.path.join(HERE, "road_model.joblib")


def load_rows(csv_path=CSV_PATH):
    with open(csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r["sentence"] for r in rows], [r["label"] for r in rows]


def make_pipeline():
    features = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1, lowercase=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
    ])
    clf = LogisticRegression(class_weight="balanced", C=10.0, max_iter=2000)
    return Pipeline([("features", features), ("clf", clf)])


def train(csv_path=CSV_PATH):
    x, y = load_rows(csv_path)
    return make_pipeline().fit(x, y)


_cached = None


def load_model(path=MODEL_PATH):
    global _cached
    if _cached is None:
        _cached = joblib.load(path)
    return _cached


if __name__ == "__main__":
    model = train()
    joblib.dump(model, MODEL_PATH, compress=3)
    print("saved", MODEL_PATH, "classes:", list(model.classes_))
