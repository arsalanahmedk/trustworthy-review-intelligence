"""Independent verification: recompute every reported number from the
submitted output files only (predictions.csv, split_ids.csv, retrieval.csv,
qa_eval.json, answers.json). Mirrors Annex A of the CCP.
Usage:  python src/evaluate.py
"""
import json, os, sys
import pandas as pd
from sklearn.metrics import accuracy_score, precision_recall_fscore_support

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs")


def main():
    splits = pd.read_csv(os.path.join(OUT, "split_ids.csv"))
    assert splits.review_id.is_unique, "duplicate review IDs in split_ids.csv"
    counts = splits.split.value_counts().to_dict()
    print("Split sizes:", counts)
    test_ids = set(splits[splits.split == "test"].review_id)
    train_ids = set(splits[splits.split == "train"].review_id)
    assert not (test_ids & train_ids), "train/test overlap!"

    pred = pd.read_csv(os.path.join(OUT, "predictions.csv"))
    print("\nClassification (recomputed from predictions.csv):")
    summary = {}
    for (model, seed), g in pred.groupby(["model", "seed"]):
        assert set(g.review_id) == test_ids, f"{model} seed {seed}: IDs != test split"
        p, r, f, _ = precision_recall_fscore_support(
            g.true_label, g.predicted_label, labels=["negative", "positive"],
            zero_division=0)
        acc = accuracy_score(g.true_label, g.predicted_label)
        summary.setdefault(model, []).append(f.mean())
        print(f"  {model:12s} seed {seed}: acc {acc:.3f} macro-F1 {f.mean():.3f} "
              f"(neg F1 {f[0]:.3f}, pos F1 {f[1]:.3f})")
    for model, f1s in summary.items():
        if len(f1s) > 1:
            print(f"  {model}: mean macro-F1 over {len(f1s)} seeds = "
                  f"{sum(f1s)/len(f1s):.3f}")

    qa = json.load(open(os.path.join(OUT, "qa_eval.json")))
    answers = {a["question_id"]: a for a in json.load(open(os.path.join(OUT, "answers.json")))}
    retr = pd.read_csv(os.path.join(OUT, "retrieval.csv"))
    print("\nRetrieval hit-rate@5 (answerable questions):")
    for method, g in retr.groupby("retriever"):
        hits = []
        for q in qa:
            if not q["answerable"]:
                continue
            top5 = g[g.question_id == q["question_id"]].sort_values("rank").review_id.tolist()
            hits.append(any(r in q["gold_review_ids"] for r in top5[:5]))
        print(f"  {method:10s} hit@5 = {sum(hits)}/{len(hits)} = {sum(hits)/len(hits):.2f}")
    unans = [q for q in qa if not q["answerable"]]
    abst = sum(answers[q["question_id"]]["abstained"] for q in unans)
    print(f"\nAbstention on unanswerable: {abst}/{len(unans)}")
    bad_cites = [a["question_id"] for a in answers.values()
                 for rid in a["cited_review_ids"] if rid not in train_ids]
    print("Cited IDs not in indexed (train) corpus:", bad_cites or "none")
    assert not bad_cites
    print("\nAll verification checks passed.")


if __name__ == "__main__":
    main()
