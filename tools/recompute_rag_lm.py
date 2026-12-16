"""Recompute LM + RAG stages only (after methodology fixes) and update
outputs/results.json + figures. Other stage results are unchanged."""
import json, os, pickle, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import tri, run_all
tri.set_seeds()
splits = tri.preprocess(tri.load_data())
with open(os.path.join(tri.DATA, "stage_cache.pkl"), "rb") as f:
    lex, nb, w2v, neighbours, lstm = pickle.load(f)
lm = tri.run_lm(splits)
rag = tri.run_rag(splits, w2v)
res = json.load(open(os.path.join(tri.OUT, "results.json")))
res["language_model"] = lm
res["rag"] = {k: v for k, v in rag.items() if k not in ("qa", "answers")}
res["ablations"]["retriever_tfidf_hit5"] = rag["tfidf_hit_at_5"]
res["ablations"]["retriever_embedding_hit5"] = rag["embedding_hit_at_5"]
json.dump(res, open(os.path.join(tri.OUT, "results.json"), "w"), indent=2, default=str)
run_all.make_figures(res)
print("results.json + figures updated")
