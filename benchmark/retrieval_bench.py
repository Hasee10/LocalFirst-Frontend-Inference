#!/usr/bin/env python3
"""Phase B1 benchmark: keyword vs BM25 vs MiniLM retrieval over the design registry.

Metrics per method (20 labelled briefs, K=5 and K=8): Recall@K, nDCG@K, MRR, mean query latency
(after warm-up), one-time load time, process RSS increase, retrieved context size (chars of top-K).
Writes evidence/benchmarks/retrieval_bench.json + a Markdown summary. No LLM inference involved.

Run:  python benchmark/retrieval_bench.py
"""
from __future__ import annotations
import json, math, os, statistics, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agent"))
from localforge import retrieval as R  # noqa: E402


def rss_mb() -> float:
    try:
        import psutil
        return psutil.Process().memory_info().rss / 2**20
    except Exception:
        return float("nan")


def ndcg(ranked, rel, k):
    dcg = sum(1 / math.log2(i + 2) for i, d in enumerate(ranked[:k]) if d in rel)
    idcg = sum(1 / math.log2(i + 2) for i in range(min(k, len(rel))))
    return dcg / idcg if idcg else 0.0


def main() -> int:
    corpus = R.load_corpus()
    by_id = {e["id"]: e for e in corpus}
    briefs = json.load(open(os.path.join(ROOT, "benchmark", "fixtures", "retrieval_briefs.json"), encoding="utf-8"))["briefs"]
    unknown = {r for b in briefs for r in b["relevant"]} - set(by_id)
    if unknown:
        raise SystemExit(f"labels reference unknown registry ids: {unknown}")
    out = {"corpus_entries": len(corpus), "briefs": len(briefs), "methods": {}}
    for kind in ("keyword", "bm25", "minilm"):
        m0, t0 = rss_mb(), time.perf_counter()
        try:
            r = R.get(kind, corpus)
        except Exception as e:
            out["methods"][kind] = {"available": False, "error": f"{type(e).__name__}: {e}"}
            continue
        load_s = time.perf_counter() - t0
        r.search("warm up query", 8)
        res = {"available": True, "load_s": round(load_s, 3), "rss_increase_mb": round(rss_mb() - m0, 1)}
        for K in (5, 8):
            rec, nd, rr, lat, ctx = [], [], [], [], []
            for b in briefs:
                t = time.perf_counter()
                hits = [i for i, _ in r.search(b["brief"], K)]
                lat.append((time.perf_counter() - t) * 1000)
                rel = set(b["relevant"])
                rec.append(len(rel & set(hits)) / len(rel))
                nd.append(ndcg(hits, rel, K))
                first = next((i for i, h in enumerate(hits) if h in rel), None)
                rr.append(1 / (first + 1) if first is not None else 0.0)
                ctx.append(sum(len(by_id[h]["text"]) for h in hits))
            res[f"@{K}"] = {"recall": round(statistics.mean(rec), 3), "ndcg": round(statistics.mean(nd), 3),
                            "mrr": round(statistics.mean(rr), 3), "latency_ms_mean": round(statistics.mean(lat), 2),
                            "latency_ms_p95": round(sorted(lat)[int(0.95 * (len(lat) - 1))], 2),
                            "context_chars_mean": round(statistics.mean(ctx))}
        res["per_brief_recall@5"] = {b["id"]: round(len(set(b["relevant"]) & {i for i, _ in r.search(b["brief"], 5)}) / len(b["relevant"]), 2) for b in briefs}
        out["methods"][kind] = res
        print(kind, json.dumps({k: v for k, v in res.items() if k != "per_brief_recall@5"}))
    os.makedirs(os.path.join(ROOT, "evidence", "benchmarks"), exist_ok=True)
    with open(os.path.join(ROOT, "evidence", "benchmarks", "retrieval_bench.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
