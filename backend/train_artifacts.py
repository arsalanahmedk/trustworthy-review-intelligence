"""Train the serving artifacts for the TRI backend API.

Reproduces the exact pipeline setup (src/tri.py): Google Play mobile app
reviews (sealuzh/app_reviews) from the local cache, stratified split from
outputs/split_ids.csv, same preprocessing (clean -> stopword drop keeping
negators -> Porter stem), TF-IDF min_df=2 sublinear max 30k +
MultinomialNB with the validation-selected n-gram range and alpha read
from outputs/results.json.

Exports plain numpy/json artifacts (no pickle) so the API runtime needs
only numpy + nltk, with no scikit-learn version coupling:
  artifacts/model.npz        vocab, idf, feature_log_prob, class_log_prior
  artifacts/rag.npz          TF-IDF matrix over the 3,200 training reviews
  artifacts/train_reviews.json  id/source/label + short masked excerpt
"""
import html
import json
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import tri  # noqa: E402  (pipeline code: tokenize, privacy patterns)

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts")
os.makedirs(ART, exist_ok=True)


def load_corpus():
    df = pd.read_csv(os.path.join(ROOT, "data", "app_reviews_clean.csv"))
    df["source"] = "app"
    splits = pd.read_csv(os.path.join(ROOT, "outputs", "split_ids.csv"))
    df = df.merge(splits, on="review_id", how="inner")
    assert len(df) == 4000, len(df)
    df["clean"] = df.text.apply(lambda t: " ".join(tri.tokenize(t)))
    return df


def excerpt(text, limit=240):
    t = html.unescape(text)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    masked, _ = tri.privacy_filter(t, use_ner=False)
    if len(masked) > limit:
        masked = masked[:limit].rsplit(" ", 1)[0] + "…"
    return masked


def main():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.metrics import accuracy_score

    df = load_corpus()
    train = df[df.split == "train"].reset_index(drop=True)
    test = df[df.split == "test"].reset_index(drop=True)
    print(f"train {len(train)}  test {len(test)}")

    with open(os.path.join(ROOT, "outputs", "results.json")) as f:
        nb_cfg = json.load(f)["models"]["tfidf_nb"]
    ngram = tuple(int(x) for x in nb_cfg["ngram"].strip("()").split(","))
    alpha = float(nb_cfg["alpha"])
    vec = TfidfVectorizer(ngram_range=ngram, min_df=2, sublinear_tf=True,
                          max_features=30000)
    Xtr = vec.fit_transform(train.clean)
    clf = MultinomialNB(alpha=alpha).fit(Xtr, train.label)

    acc = accuracy_score(test.label, clf.predict(vec.transform(test.clean)))
    report_acc = float(nb_cfg["test"]["accuracy"])
    print(f"TF-IDF+NB test accuracy: {acc:.5f} (report: {report_acc:.5f})")
    assert abs(acc - report_acc) < 1e-9, "serving model must match the report"

    vocab = np.array(vec.get_feature_names_out().tolist(), dtype=str)
    np.savez_compressed(
        os.path.join(ART, "model.npz"),
        vocab=vocab,
        idf=vec.idf_.astype(np.float32),
        feature_log_prob=clf.feature_log_prob_.astype(np.float32),
        class_log_prior=clf.class_log_prior_.astype(np.float64),
    )
    X = Xtr.tocsr().astype(np.float32)
    np.savez_compressed(
        os.path.join(ART, "rag.npz"),
        indices=X.indices, indptr=X.indptr, data=X.data,
        shape=np.array(X.shape),
    )
    reviews = [{
        "id": r.review_id,
        "source": "Google Play",
        "label": "positive" if r.label == 1 else "negative",
        "excerpt": excerpt(r.text),
    } for r in train.itertuples()]
    with open(os.path.join(ART, "train_reviews.json"), "w") as f:
        json.dump(reviews, f)
    meta = {
        "model": f"TF-IDF {ngram}-grams + Multinomial Naive Bayes (alpha={alpha})",
        "corpus": "Google Play mobile app reviews (sealuzh/app_reviews): "
                  "4,000 balanced reviews; trained on 3,200",
        "test_accuracy": round(acc, 4),
        "train_reviews": int(len(train)),
    }
    with open(os.path.join(ART, "meta.json"), "w") as f:
        json.dump(meta, f)
    for name in ("model.npz", "rag.npz", "train_reviews.json"):
        p = os.path.join(ART, name)
        print(name, f"{os.path.getsize(p)/1e6:.2f} MB")


if __name__ == "__main__":
    main()
