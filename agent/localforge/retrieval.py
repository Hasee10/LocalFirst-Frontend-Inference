"""Design retrieval (Phase B1): pick compact, relevant registry guidance for a brief.

Three interchangeable retrievers over knowledge/design_registry.json:
  keyword  — token-overlap scoring (the engine's original skill-selection approach)
  bm25     — Okapi BM25, pure Python (no dependency)
  minilm   — all-MiniLM-L6-v2 sentence embeddings, quantized ONNX (AVX2), OPTIONAL: requires
             onnxruntime + tokenizers + numpy and the pinned model under models/micro/. If anything is
             missing the engine falls back to BM25 — retrieval never blocks generation.
Corpus embeddings are cached on disk (runtime/cache, keyed by corpus hash + model revision).
"""
from __future__ import annotations
import hashlib, json, math, os, re
from collections import Counter
from .core import LF_ROOT

REGISTRY_PATH = os.path.join(LF_ROOT, "knowledge", "design_registry.json")
# Optional dependencies may be installed project-locally by scripts/setup.py --with-retrieval.
_PYLIB = os.path.join(LF_ROOT, "runtime", "pylib")
if os.path.isdir(_PYLIB):
    import sys as _sys
    if _PYLIB not in _sys.path:
        _sys.path.append(_PYLIB)
MINILM_REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MINILM_DIR = os.path.join(LF_ROOT, "models", "micro", "all-MiniLM-L6-v2", MINILM_REV)
CACHE_DIR = os.path.join(LF_ROOT, "runtime", "cache")
_STOP = set("a an the and or for of to in on with by is are be as at from that this it its our your we you "
            "their they them who what how show shows need needs must should can will into over very lots "
            "page site website feel".split())


def load_corpus(path: str = REGISTRY_PATH) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["entries"]


def _toks(s: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", (s or "").lower()) if t not in _STOP and len(t) > 1]


def _stem(t: str) -> str:
    for suf in ("ings", "ing", "ies", "es", "s", "ed", "al"):
        if len(t) > len(suf) + 3 and t.endswith(suf):
            return t[: -len(suf)]
    return t


class KeywordRetriever:
    name = "keyword"

    def __init__(self, corpus):
        self.corpus = corpus
        self.docs = [set(_toks(e["text"] + " " + e["id"].replace(".", " "))) for e in corpus]

    def search(self, query: str, k: int = 5) -> list[tuple[str, float]]:
        q = set(_toks(query))
        scored = [(e["id"], float(len(q & d))) for e, d in zip(self.corpus, self.docs)]
        return sorted(scored, key=lambda x: -x[1])[:k]


class BM25Retriever:
    name = "bm25"

    def __init__(self, corpus, k1: float = 1.4, b: float = 0.75):
        self.corpus, self.k1, self.b = corpus, k1, b
        self.docs = [[_stem(t) for t in _toks(e["text"] + " " + e["id"].replace(".", " "))] for e in corpus]
        self.avg = sum(len(d) for d in self.docs) / max(1, len(self.docs))
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.tf = [Counter(d) for d in self.docs]

    def search(self, query: str, k: int = 5) -> list[tuple[str, float]]:
        q = [_stem(t) for t in _toks(query)]
        out = []
        for e, tf, d in zip(self.corpus, self.tf, self.docs):
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
            out.append((e["id"], s))
        return sorted(out, key=lambda x: -x[1])[:k]


class MiniLMRetriever:
    name = "minilm"

    def __init__(self, corpus, model_dir: str = MINILM_DIR):
        import numpy as np                       # optional deps: import errors propagate to caller
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.np = np
        self.corpus = corpus
        so = ort.SessionOptions()
        so.intra_op_num_threads = 2              # leave cores for the LLM / browser on small CPUs
        self.sess = ort.InferenceSession(os.path.join(model_dir, "model_quint8_avx2.onnx"), so,
                                         providers=["CPUExecutionProvider"])
        self.tok = Tokenizer.from_file(os.path.join(model_dir, "tokenizer.json"))
        self.tok.enable_truncation(max_length=256)
        self.tok.enable_padding(pad_id=0, pad_token="[PAD]")
        self.inputs = {i.name for i in self.sess.get_inputs()}
        self.mat = self._corpus_embeddings()

    def _embed(self, texts: list[str]):
        np = self.np
        enc = self.tok.encode_batch(texts)
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        out = self.sess.run(None, feed)[0]                     # (batch, seq, 384) token embeddings
        m = mask[..., None].astype(np.float32)
        v = (out * m).sum(1) / np.clip(m.sum(1), 1e-9, None)   # mean pooling (sentence-transformers)
        return v / np.linalg.norm(v, axis=1, keepdims=True)

    def _corpus_embeddings(self):
        np = self.np
        texts = [e["text"] for e in self.corpus]
        key = hashlib.sha256((MINILM_REV + "\n".join(texts)).encode()).hexdigest()[:16]
        os.makedirs(CACHE_DIR, exist_ok=True)
        p = os.path.join(CACHE_DIR, f"registry_minilm_{key}.npy")
        if os.path.isfile(p):
            return np.load(p)
        mat = np.concatenate([self._embed(texts[i:i + 16]) for i in range(0, len(texts), 16)])
        np.save(p, mat)
        return mat

    def search(self, query: str, k: int = 5) -> list[tuple[str, float]]:
        q = self._embed([query])[0]
        sims = self.mat @ q
        idx = sims.argsort()[::-1][:k]
        return [(self.corpus[i]["id"], float(sims[i])) for i in idx]


def get(kind: str = "auto", corpus=None):
    """Return a retriever. 'auto' prefers MiniLM when available and falls back to BM25."""
    corpus = corpus or load_corpus()
    if kind in ("auto", "minilm"):
        try:
            return MiniLMRetriever(corpus)
        except Exception as e:  # missing optional deps/model -> deterministic fallback
            if kind == "minilm":
                raise
            r = BM25Retriever(corpus)
            r.fallback_reason = f"{type(e).__name__}: {e}"
            return r
    return {"keyword": KeywordRetriever, "bm25": BM25Retriever}[kind](corpus)


APP_KINDS = ("app", "widget")          # V5 application patterns; marketing retrieval never sees them


def guidance(query: str, k: int = 6, kind: str = "auto", max_chars: int = 600,
             kinds: "tuple[str, ...] | None" = None) -> tuple[str, list[str]]:
    """Compact guidance block for a prompt + the ids used (recorded for evidence).
    kinds=None -> the original marketing vocabulary only (application entries excluded, so marketing
    rankings are unchanged); kinds=APP_KINDS -> application patterns and widgets only."""
    allow = (lambda e: e["kind"] in kinds) if kinds else (lambda e: e["kind"] not in APP_KINDS)
    corpus = [e for e in load_corpus() if allow(e)]      # own sub-corpus: BM25 IDF / MiniLM cache unchanged
    by_id = {e["id"]: e for e in corpus}
    hits = get(kind, corpus).search(query, k)
    lines, used = [], []
    for i, _ in hits:
        text = by_id[i]["text"]
        if len(text) > 110:                       # compact: the gist of each capability, not the essay
            text = text[:110].rsplit(" ", 1)[0] + "…"
        line = f"- {i}: {text}"
        if sum(len(x) + 1 for x in lines) + len(line) > max_chars:
            break
        lines.append(line); used.append(i)
    return "\n".join(lines), used
