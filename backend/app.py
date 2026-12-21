"""Trustworthy Review Intelligence — backend API.

Serves the exact model from the CCP pipeline: TF-IDF + Multinomial Naive
Bayes trained on the 3,200-review training split of the balanced Google
Play mobile-app-review corpus (4,000 reviews), RAG retrieval over those
same training reviews with citations and abstention, and the regex
privacy filter. Model metadata (configuration, corpus, test accuracy) is
read from artifacts/meta.json, written by train_artifacts.py. Artifacts are plain numpy/json exported by
train_artifacts.py — no pickle, no scikit-learn at runtime.

Endpoints:
  GET  /api/health
  POST /api/sentiment  {"text": "..."}
  POST /api/ask        {"question": "..."}
  POST /api/privacy    {"text": "..."}
"""
import json
import math
import os
import re
from collections import Counter

import numpy as np
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from nltk.stem import PorterStemmer
from pydantic import BaseModel, Field

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts")

# --- preprocessing: identical to src/tri.py (clean -> stopwords -> stem) ---
STOP = set("""a an the and or but if then else of at by for with about into through
after over between out against during without before under around among i me my we
our you your he him his she her it its they them their this that these those am is
are was were be been being have has had do does did as so than too can will just
should now in on to from up down""".split())
NEGATORS = {"not", "no", "never", "cannot", "n't", "hardly", "barely", "scarcely"}
_stemmer = PorterStemmer()


def clean_text(text):
    t = re.sub(r"<[^>]+>", " ", text)
    t = re.sub(r"https?://\S+|www\.\S+", " URL ", t)
    t = t.replace("n't", " not").replace("'re", " are").replace("'ve", " have")
    t = re.sub(r"([!?]){2,}", r" \1 ", t)
    return t


def tokenize(text):
    toks = re.findall(r"[a-z]+", clean_text(text).lower())
    toks = [t for t in toks if t not in STOP or t in NEGATORS]
    return [_stemmer.stem(t) for t in toks]


# --- artifacts ---
_m = np.load(os.path.join(ART, "model.npz"), allow_pickle=False)
VOCAB = {w: i for i, w in enumerate(_m["vocab"].tolist())}
IDF = _m["idf"].astype(np.float64)
FLP = _m["feature_log_prob"].astype(np.float64)      # [class][feature]
CLP = _m["class_log_prior"].astype(np.float64)
_r = np.load(os.path.join(ART, "rag.npz"), allow_pickle=False)
RAG_INDICES, RAG_INDPTR, RAG_DATA = _r["indices"], _r["indptr"], _r["data"]
RAG_SHAPE = tuple(_r["shape"].tolist())
with open(os.path.join(ART, "train_reviews.json")) as f:
    REVIEWS = json.load(f)
with open(os.path.join(ART, "meta.json")) as f:
    META = json.load(f)


def tfidf_vector(tokens):
    """Replicates TfidfVectorizer(ngram_range=(1,2), sublinear_tf=True,
    norm='l2') transform for one document. Returns {feature_index: value}."""
    feats = list(tokens) + [f"{a} {b}" for a, b in zip(tokens, tokens[1:])]
    counts = Counter(f for f in feats if f in VOCAB)
    vec = {}
    for f, c in counts.items():
        i = VOCAB[f]
        vec[i] = (1.0 + math.log(c)) * IDF[i]
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return {i: v / norm for i, v in vec.items()}


# --- privacy: pipeline regex patterns (src/tri.py PII_PATTERNS + HANDLE)
# hardened at the serving layer against obfuscation: word-form emails and
# numbers (English + Roman Urdu), spaced/dotted digits, unicode digits,
# zero-width characters, hxxp links, mixed separators. A normalization
# pass runs first so tricks like fullwidth/Arabic-Indic digits or
# zero-width joiners cannot slip past the patterns. ---
_NUM_WORD = (r"(?:zero|oh|one|two|three|four|five|six|seven|eight|nine"
             r"|sifar|aik|ek|do|teen|char|chaar|paanch|panch|chhe|chhay"
             r"|saat|aath|nau)")
_DIGIT_MAP = {}
for _i in range(10):
    _DIGIT_MAP[chr(0xFF10 + _i)] = str(_i)   # fullwidth
    _DIGIT_MAP[chr(0x660 + _i)] = str(_i)    # Arabic-Indic
    _DIGIT_MAP[chr(0x6F0 + _i)] = str(_i)    # Extended Arabic-Indic (Urdu)
_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\ufeff\u00ad"), None)


def _normalize(text):
    text = text.translate(_ZERO_WIDTH)
    return "".join(_DIGIT_MAP.get(c, c) for c in text)


PII_PATTERNS = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
    # spaced email, TLD-checked so "@ ahmed . raza" stays a handle
    ("EMAIL", re.compile(
        r"\b[\w.+-]+\s*@\s*[\w-]+\s*\.\s*"
        r"(?:com|pk|net|org|io|edu|gov|info|biz|co|me)\b", re.IGNORECASE)),
    # obfuscated email: local (dot word)* at/[at]/(at) domain (dot tld)+
    ("EMAIL", re.compile(
        r"\b[\w]+(?:\s*(?:\[dot\]|\(dot\)|\bdot\b)\s*[\w]+|\.[\w]+)*\s*"
        r"(?:\[at\]|\(at\)|\bat\b)\s*"
        r"[\w]+(?:\s*(?:\[dot\]|\(dot\)|\bdot\b)\s*[\w]+|\.[\w]+)+\b",
        re.IGNORECASE)),
    ("URL", re.compile(r"(?:https?|hxxps?)://\S+|www\.\S+", re.IGNORECASE)),
    ("URL", re.compile(r"\b[\w-]+\[dot\][\w.-]+(?:/\S*)?", re.IGNORECASE)),
    # word-form URL: drive dot example dot com (slash page)?
    ("URL", re.compile(
        r"\b[\w]+(?:\s+dot\s+[\w]+)*\s+dot\s+"
        r"(?:com|pk|net|org|io|edu|gov|info|biz)\b"
        r"(?:\s+slash\s+[\w]+(?:\s+slash\s+[\w]+)*)?",
        re.IGNORECASE)),
    ("CNIC", re.compile(r"\b\d{5}[ -]\d{7}[ -]\d\b")),
    ("CARD", re.compile(r"\b\d(?:[ .-]?\d){12,15}\b")),
    # international grouped: +92-333-987-65-43 / 0092 333 9876543
    ("PHONE", re.compile(r"(?:\+|00)\d{1,3}(?:[ -]\d{2,4}){2,5}\b")),
    ("PHONE", re.compile(
        r"(?:\+\d{1,3}[ -]?)?\(?\d{3,4}\)?[ .-]?\d{3,4}[ .-]?\d{4}\b")),
    ("PHONE", re.compile(r"\b\d{4}/\d{7}\b")),
    # digits spaced one by one: 0 3 2 1 - 5 5 5 - 7 7 8 8
    ("PHONE", re.compile(r"\b(?:\d[\s-]{1,3}){9,12}\d\b")),
    # number spelled out in words (7+ words, English or Roman Urdu),
    # optionally mixed with single digits
    ("PHONE", re.compile(
        r"\b" + _NUM_WORD + r"(?:[\s,]+" + _NUM_WORD + r"){6,}\b",
        re.IGNORECASE)),
    ("PHONE", re.compile(
        r"\b(?:" + _NUM_WORD + r"|\d)(?:[\s,]+(?:" + _NUM_WORD + r"|\d)){8,}\b",
        re.IGNORECASE)),
    # handle, possibly spaced/dotted: @ ahmed . raza . official
    ("HANDLE", re.compile(r"@\s*[A-Za-z][\w]{2,}(?:\s*\.\s*[\w]+)*")),
]


def privacy_filter(text):
    counts = Counter()
    out = _normalize(text)
    for tag, pat in PII_PATTERNS:
        out, k = pat.subn(f"[{tag}]", out)
        if k:
            counts[tag] += k
    return out, dict(counts)


# --- app ---
app = FastAPI(title="Trustworthy Review Intelligence API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://arsalanahmedk.github.io",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class TextIn(BaseModel):
    text: str = Field(max_length=5000)


class AskIn(BaseModel):
    question: str = Field(max_length=1000)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "model": META["model"],
        "corpus": META["corpus"],
        "test_accuracy": META["test_accuracy"],
    }


@app.post("/api/sentiment")
def sentiment(body: TextIn):
    tokens = tokenize(body.text)
    vec = tfidf_vector(tokens)
    logp = CLP.copy()
    for i, v in vec.items():
        logp += v * FLP[:, i]
    p = np.exp(logp - logp.max())
    p = p / p.sum()
    label = int(np.argmax(p))
    # evidence: unigram features present, ranked by contribution to verdict
    diff = FLP[1] - FLP[0]
    inv_vocab = None
    evidence = []
    for i, v in vec.items():
        contrib = v * diff[i]
        if abs(contrib) < 1e-9:
            continue
        if inv_vocab is None:
            inv_vocab = {idx: w for w, idx in VOCAB.items()}
        word = inv_vocab[i]
        if " " in word:
            continue
        evidence.append({
            "word": word,
            "weight": round(float(contrib), 4),
            "direction": "positive" if contrib > 0 else "negative",
        })
    evidence.sort(key=lambda e: -abs(e["weight"]))
    return {
        "label": "positive" if label == 1 else "negative",
        "confidence": round(float(p[label]) * 100, 1),
        "probabilities": {
            "negative": round(float(p[0]), 4),
            "positive": round(float(p[1]), 4),
        },
        "evidence": evidence[:8],
        "engine": "backend TF-IDF + Naive Bayes",
    }


# personal-data / external-fact questions no review corpus can support
# (same intent guardrail idea as the pipeline's abstention design)
GUARDRAIL = re.compile(
    r"\b(password|wi-?fi|phone number|email address|home address|"
    r"credit card|ticket price|opening hours|how much does it cost|"
    r"revenue|earnings|ceo|founder|developer'?s personal)\b",
    re.IGNORECASE,
)
ABSTAIN_THRESHOLD = 0.08  # pipeline tuning threshold (src/tri.py run_rag)


@app.post("/api/ask")
def ask(body: AskIn):
    q = tfidf_vector(tokenize(body.question))
    sims = np.zeros(RAG_SHAPE[0], dtype=np.float64)
    if q:
        q_idx = np.array(sorted(q.keys()))
        q_val = np.array([q[i] for i in q_idx])
        # sparse matrix-vector product over the stored CSR index
        rows = np.repeat(np.arange(RAG_SHAPE[0]), np.diff(RAG_INDPTR))
        mask = np.isin(RAG_INDICES, q_idx)
        pos = np.searchsorted(q_idx, RAG_INDICES[mask])
        np.add.at(sims, rows[mask], RAG_DATA[mask] * q_val[pos])
    order = np.argsort(-sims)[:5]
    retrieved = [{
        "id": REVIEWS[i]["id"],
        "source": REVIEWS[i]["source"],
        "label": REVIEWS[i]["label"],
        "similarity": round(float(sims[i]), 4),
        "excerpt": REVIEWS[i]["excerpt"],
    } for i in order if sims[i] > 0.02]

    if GUARDRAIL.search(body.question) or not retrieved or retrieved[0]["similarity"] < ABSTAIN_THRESHOLD:
        return {
            "abstained": True,
            "answer": ("I don’t know — the reviews don’t contain enough evidence "
                       "to answer that. Rather than invent an answer, the "
                       "system abstains."),
            "retrieved": retrieved,
            "engine": f"backend TF-IDF retrieval over {META['train_reviews']:,} training reviews",
        }
    top = retrieved[:3]
    pos = sum(1 for r in top if r["label"] == "positive")
    mood = ("consistently positive" if pos == len(top)
            else "consistently negative" if pos == 0
            else "mostly positive, with some criticism" if pos > len(top) / 2
            else "mostly negative, with some praise")
    quotes = " ".join(
        f"“{r['excerpt'].split('. ')[0].rstrip('.')}.” [{r['id']}]" for r in top)
    return {
        "abstained": False,
        "answer": f"Reviewers are {mood} on this. {quotes}",
        "retrieved": retrieved,
        "engine": f"backend TF-IDF retrieval over {META['train_reviews']:,} training reviews",
    }


@app.post("/api/privacy")
def privacy(body: TextIn):
    masked, counts = privacy_filter(body.text)
    return {"masked": masked, "counts": counts,
            "engine": "backend regex privacy filter"}
