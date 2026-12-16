"""Fast unit tests (no training): preprocessing, lexicon negation, privacy,
output-file formats. Run: python -m pytest tests/ -q  (or plain python)."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import tri

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_tokenize_keeps_negation():
    toks = tri.tokenize("The film was not good at all!<br />")
    assert "not" in toks and "good" in toks


def test_stemming_collapses_variants():
    assert tri.stem("loved") == tri.stem("loving")


def test_lexicon_negation_flips():
    pos = tri.lexicon_scores(["The acting was great and the story was wonderful."])[0]
    neg = tri.lexicon_scores(["The acting was not great and the story was not wonderful."])[0]
    assert pos > 0 and neg < 0


def test_privacy_masks_planted():
    masked, counts = tri.privacy_filter(
        "Mail ahmed.khan92@gmail.com or call 0300-1234567, card 4242 4242 4242 4242.")
    assert "ahmed.khan92@gmail.com" not in masked
    assert "0300-1234567" not in masked
    assert "4242" not in masked


def test_output_formats():
    import pandas as pd
    out = os.path.join(ROOT, "outputs")
    pred = pd.read_csv(os.path.join(out, "predictions.csv"))
    assert list(pred.columns) == ["review_id", "model", "seed", "true_label", "predicted_label"]
    assert set(pred.model) == {"lexicon", "tfidf_nb", "lstm", "transformer"}
    splits = pd.read_csv(os.path.join(out, "split_ids.csv"))
    assert list(splits.columns) == ["review_id", "split"]
    assert splits.review_id.is_unique
    qa = json.load(open(os.path.join(out, "qa_eval.json")))
    assert len(qa) == 20 and sum(q["answerable"] for q in qa) == 15
    answers = json.load(open(os.path.join(out, "answers.json")))
    assert len(answers) == 20
    retr = pd.read_csv(os.path.join(out, "retrieval.csv"))
    assert list(retr.columns) == ["question_id", "retriever", "rank", "review_id"]
    assert set(retr.retriever) == {"tfidf", "embedding"}


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
    print("All tests passed.")
