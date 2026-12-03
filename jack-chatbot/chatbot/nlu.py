"""Intent classification: word + character TF-IDF features, logistic regression."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from .entities import extract_streams

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "training_data.json"
MODEL_PATH = ROOT / "models" / "intent_model.joblib"


@dataclass
class Prediction:
    intent: str
    confidence: float
    ranking: list[tuple[str, float]]


def build_pipeline() -> Pipeline:
    features = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
        # character n-grams make the model tolerant to typos ("admision")
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
    ])
    return Pipeline([
        ("features", features),
        ("clf", LogisticRegression(C=20, max_iter=3000, class_weight="balanced")),
    ])


def load_examples(path: Path = DATA_PATH) -> tuple[list[str], list[str]]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    # After course names are masked, "fees for mba" and "fees for b.com" are the
    # same sentence, so drop the duplicates instead of over-weighting them.
    seen = dict.fromkeys((extract_streams(r["text"])[0], r["intent"]) for r in rows)
    return [t for t, _ in seen], [i for _, i in seen]


class IntentClassifier:
    def __init__(self, pipeline: Pipeline):
        self.pipeline = pipeline

    @classmethod
    def train(cls, data_path: Path = DATA_PATH) -> "IntentClassifier":
        texts, labels = load_examples(data_path)
        pipe = build_pipeline()
        pipe.fit(texts, labels)
        return cls(pipe)

    def save(self, path: Path = MODEL_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.pipeline, path)

    @classmethod
    def load(cls, path: Path = MODEL_PATH) -> "IntentClassifier":
        return cls(joblib.load(path))

    @classmethod
    def load_or_train(cls) -> "IntentClassifier":
        if MODEL_PATH.exists():
            try:
                return cls.load()
            except Exception:  # stale model from another scikit-learn version
                pass
        model = cls.train()
        model.save()
        return model

    def predict(self, masked_text: str) -> Prediction:
        probs = self.pipeline.predict_proba([masked_text])[0]
        classes = self.pipeline.classes_
        order = probs.argsort()[::-1]
        ranking = [(str(classes[i]), float(probs[i])) for i in order[:3]]
        return Prediction(ranking[0][0], ranking[0][1], ranking)
