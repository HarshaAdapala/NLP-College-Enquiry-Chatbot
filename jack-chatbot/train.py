"""Train the intent model and report cross-validated accuracy.

Run:  python train.py
"""
from sklearn.model_selection import StratifiedKFold, cross_val_score

from chatbot.nlu import MODEL_PATH, IntentClassifier, build_pipeline, load_examples


def main() -> None:
    texts, labels = load_examples()
    print(f"{len(texts)} unique training sentences, {len(set(labels))} intents")

    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=1)
    scores = cross_val_score(build_pipeline(), texts, labels, cv=folds)
    print(f"5-fold cross-validation accuracy: {scores.mean():.1%}")

    IntentClassifier.train().save()
    print(f"model saved to {MODEL_PATH}")


if __name__ == "__main__":
    main()
