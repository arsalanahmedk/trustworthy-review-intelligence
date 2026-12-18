"""End-to-end run: data -> 4 classifiers -> LM/slices/ablations/bias/privacy
-> RAG -> outputs/*.csv|json, figures/*.png, outputs/results.json.
The notebook calls the same stage functions from src/tri.py.
Usage:  python src/run_all.py
"""
import json, os, sys, time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tri
from tri import OUT, FIG, LABEL_NAME

MODEL_NAMES = {"lexicon": "Lexicon (POS+negation)", "tfidf_nb": "TF-IDF + Naive Bayes",
               "lstm": "LSTM + Word2Vec", "transformer": "BERT-mini (fine-tuned)"}


def make_figures(results):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 12})
    names = [MODEL_NAMES[k] for k in MODEL_NAMES]
    f1s = [results["models"][k]["test"]["macro_f1"] for k in MODEL_NAMES]
    accs = [results["models"][k]["test"]["accuracy"] for k in MODEL_NAMES]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = np.arange(len(names))
    ax.bar(x - 0.2, accs, 0.4, label="Accuracy", color="#6D28D9")
    ax.bar(x + 0.2, f1s, 0.4, label="Macro-F1", color="#F59E0B")
    for i, v in enumerate(f1s):
        ax.text(i + 0.2, v + 0.015, f"{v:.3f}", ha="center", fontsize=9)
    ax.set_xticks(x, names, rotation=12, ha="right")
    ax.set_ylim(0, 1.05); ax.set_ylabel("Held-out test score")
    ax.set_title(f"Sentiment classifiers — held-out test set "
                 f"(n={results['dataset']['splits']['test']['n']})")
    ax.legend(); fig.tight_layout()
    fig.savefig(os.path.join(FIG, "model_comparison.png"), dpi=200); plt.close(fig)

    fig, axes = plt.subplots(1, 4, figsize=(11, 3.2))
    for ax, k in zip(axes, MODEL_NAMES):
        cm = np.array(results["models"][k]["test"]["confusion_matrix"])
        ax.imshow(cm, cmap="Purples", vmin=0, vmax=cm.max())
        for i in range(2):
            for j in range(2):
                ax.text(j, i, cm[i, j], ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
        ax.set_xticks([0, 1], ["neg", "pos"]); ax.set_yticks([0, 1], ["neg", "pos"])
        ax.set_title(MODEL_NAMES[k], fontsize=9)
        ax.set_xlabel("predicted"); ax.set_ylabel("true")
    fig.suptitle("Confusion matrices — held-out test set")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "confusion_matrices.png"), dpi=200)
    plt.close(fig)

    rag = results["rag"]
    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    ax.bar(["TF-IDF\nretriever", "Embedding\nretriever"],
           [rag["tfidf_hit_at_5"], rag["embedding_hit_at_5"]],
           color=["#6D28D9", "#F59E0B"])
    ax.set_ylim(0, 1.1); ax.set_ylabel("Hit-rate@5 (15 answerable questions)")
    ax.set_title("Retriever comparison")
    for i, v in enumerate([rag["tfidf_hit_at_5"], rag["embedding_hit_at_5"]]):
        ax.text(i, v + 0.03, f"{v:.2f}", ha="center")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "retrieval.png"), dpi=200)
    plt.close(fig)

    lm = results["language_model"]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    labels = ["Validation", "Test", "Test:\nIMDb", "Test:\nYelp", "Test:\nlong",
              "Test:\nnegation"]
    vals = [lm["valid_perplexity"], lm["test_perplexity"],
            lm["test_imdb_perplexity"], lm["test_yelp_perplexity"],
            lm["test_long_perplexity"], lm["test_negation_perplexity"]]
    ax.bar(labels, vals, color=["#6D28D9", "#8B5CF6", "#2563EB", "#0D9488",
                                "#F59E0B", "#B45309"])
    ax.set_ylabel("Trigram perplexity (lower = more predictable)")
    ax.set_title("N-gram language model perplexity")
    for i, v in enumerate(vals):
        ax.text(i, v + max(vals) * 0.02, f"{v:.0f}", ha="center")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "perplexity.png"), dpi=200)
    plt.close(fig)


def main():
    t_start = time.time()
    tri.set_seeds()
    timings = {}
    def stage(name, fn, *a, **kw):
        t0 = time.time(); out = fn(*a, **kw)
        timings[name] = round(time.time() - t0, 1)
        print(f"[{name}] {timings[name]}s")
        return out

    splits = stage("load_data", tri.load_data)
    splits = stage("preprocess", tri.preprocess, splits)
    cache_path = os.path.join(tri.DATA, "stage_cache.pkl")
    if os.environ.get("TRI_USE_CACHE") and os.path.exists(cache_path):
        import pickle
        with open(cache_path, "rb") as f:
            lex, nb, w2v, neighbours, lstm = pickle.load(f)
        print("[cache] lexicon/NB/Word2Vec/LSTM loaded from stage cache")
    else:
        lex = stage("lexicon", tri.run_lexicon, splits)
        nb = stage("tfidf_nb", tri.run_nb, splits)
        w2v, neighbours = stage("word2vec", tri.run_word2vec, splits)
        lstm = stage("lstm_3seeds", tri.run_lstm, splits, w2v)
        import pickle
        with open(cache_path, "wb") as f:
            pickle.dump((lex, nb, w2v, neighbours, lstm), f)
    bert = stage("transformer", tri.run_transformer, splits)
    lm = stage("language_model", tri.run_lm, splits)
    privacy = stage("privacy", tri.run_privacy)
    bias = stage("bias_probe", tri.run_bias, nb)
    rag = stage("rag", tri.run_rag, splits, w2v)
    return assemble_and_save(splits, lex, nb, neighbours, lstm, bert, lm,
                             privacy, bias, rag, timings, t_start)


def assemble_and_save(splits, lex, nb, neighbours, lstm, bert, lm, privacy,
                      bias, rag, timings=None, t_start=None):
    """Write predictions.csv / results.json / figures from stage outputs.
    Called by main() and by the notebook (same code path, no re-training)."""
    timings = timings or {}
    t_start = t_start or time.time()
    test = splits["test"]
    lstm_mean_pred = (np.mean([lstm[s]["proba_test"] for s in lstm], axis=0) > 0.5).astype(int)
    preds = {"lexicon": lex["pred_test"], "tfidf_nb": nb["pred_test"],
             "lstm": lstm_mean_pred, "transformer": bert["pred_test"]}
    slices = tri.slice_results(test, preds)
    errors = tri.error_analysis(test, preds)

    # predictions.csv — one row per model/seed/review (spec format)
    rows = []
    def add(model, seed, pred):
        for rid, yt, yp in zip(test.review_id, test.label, pred):
            rows.append({"review_id": rid, "model": model, "seed": seed,
                         "true_label": LABEL_NAME[int(yt)],
                         "predicted_label": LABEL_NAME[int(yp)]})
    add("lexicon", 42, lex["pred_test"])
    add("tfidf_nb", 42, nb["pred_test"])
    for s in sorted(lstm):
        add("lstm", s, lstm[s]["pred_test"])
    add("transformer", 42, bert["pred_test"])
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "predictions.csv"), index=False)

    def model_block(pred, valid_f1, extra=None):
        b = {"test": tri.metrics(test.label.values, pred), "valid_macro_f1": valid_f1}
        if extra:
            b.update(extra)
        return b
    lstm_seed_f1 = [tri.metrics(test.label.values, lstm[s]["pred_test"])["macro_f1"]
                    for s in sorted(lstm)]
    results = {
        "dataset": {"name": "Combined two-domain review corpus: IMDb movie reviews "
                            "(Maas et al. 2011) via Hugging Face stanfordnlp/imdb, "
                            "official train split + Yelp business reviews "
                            "(Zhang et al. 2015) via Hugging Face "
                            "fancyzhx/yelp_polarity, train split",
                    "subset": int(sum(len(p) for p in splits.values())),
                    "sources": {s: int(sum((p.source == s).sum()
                                           for p in splits.values()))
                                for s in ("imdb", "yelp")},
                    "splits": {k: {"n": int(len(v)),
                                   "positive": int((v.label == 1).sum()),
                                   "negative": int((v.label == 0).sum()),
                                   "imdb": int((v.source == "imdb").sum()),
                                   "yelp": int((v.source == "yelp").sum()),
                                   "mean_words": float(v.n_words.mean())}
                               for k, v in splits.items()},
                    "seed": 42},
        "models": {
            "lexicon": model_block(lex["pred_test"], lex["valid_macro_f1"],
                                   {"neutral_band_threshold": lex["threshold"],
                                    "neutral_band_rate_test": lex["neutral_rate"]}),
            "tfidf_nb": model_block(nb["pred_test"], nb["valid_macro_f1"],
                                    {"ngram": str(nb["ngram"]), "alpha": nb["alpha"],
                                     "grid": nb["grid"], "bow_valid_f1": nb["bow_valid_f1"]}),
            "lstm": model_block(lstm_mean_pred,
                                float(np.mean([lstm[s]["valid_macro_f1"] for s in lstm])),
                                {"seeds": sorted(lstm), "seed_test_macro_f1": lstm_seed_f1,
                                 "seed_test_macro_f1_mean": float(np.mean(lstm_seed_f1)),
                                 "seed_test_macro_f1_std": float(np.std(lstm_seed_f1))}),
            "transformer": model_block(bert["pred_test"], bert["valid_macro_f1"],
                                       {"model_name": bert["model_name"],
                                        "epochs": bert["epochs"], "max_len": bert["max_len"],
                                        "seeds": [42]}),
        },
        "word2vec_neighbours": neighbours,
        "language_model": lm,
        "slices": slices,
        "ablations": {
            "lexicon_without_negation_valid_f1": lex["ablation_no_negation_valid_f1"],
            "lexicon_with_negation_valid_f1": lex["valid_macro_f1"],
            "nb_raw_text_valid_f1": nb["ablation_raw_valid_f1"],
            "nb_preprocessed_valid_f1": nb["valid_macro_f1"],
            "nb_bow_valid_f1": nb["bow_valid_f1"],
            "nb_tfidf_valid_f1": nb["valid_macro_f1"],
            "privacy_filter_off_leaks": privacy["planted"],
            "privacy_filter_on_leaks": privacy["planted"] - privacy["caught"],
            "retriever_tfidf_hit5": rag["tfidf_hit_at_5"],
            "retriever_embedding_hit5": rag["embedding_hit_at_5"],
        },
        "bias_probe": bias,
        "privacy": {k: v for k, v in privacy.items() if k != "details"},
        "privacy_details": privacy["details"],
        "rag": {k: v for k, v in rag.items() if k not in ("qa", "answers")},
        "error_analysis": errors,
        "timings_seconds": timings,
        "total_runtime_seconds": round(time.time() - t_start, 1),
    }
    with open(os.path.join(OUT, "results.json"), "w") as f:
        json.dump(results, f, indent=2, default=str)
    make_figures(results)
    print("\n=== HELD-OUT TEST RESULTS ===")
    for k in MODEL_NAMES:
        m = results["models"][k]["test"]
        print(f"{MODEL_NAMES[k]:28s} acc {m['accuracy']:.3f}  macro-F1 {m['macro_f1']:.3f}")
    print(f"Total runtime {results['total_runtime_seconds']}s")
    return results


if __name__ == "__main__":
    main()
