"""Ollama HTTP client for the LocalForge agent, with evidence capture + redaction."""
from __future__ import annotations
import json, os, time, urllib.request
from datetime import datetime, timezone
from .core import redact, BudgetError

def _rate_fields(resp: dict) -> dict:
    """prompt_eval_ms / eval_ms from the runtime's nanosecond durations, plus tokens-per-second rates.
    Missing durations (e.g. a failed request) give None, never a fabricated number."""
    def ms(key):
        v = resp.get(key)
        return round(v / 1e6) if isinstance(v, (int, float)) and v > 0 else None

    def rate(count_key, dur_key):
        c, d = resp.get(count_key), resp.get(dur_key)
        # A rate from 0-1 tokens (e.g. a cache prime) is noise, not a measurement.
        if isinstance(c, (int, float)) and c >= 2 and isinstance(d, (int, float)) and d > 0:
            return round(c / (d / 1e9), 2)
        return None

    return {"prompt_eval_ms": ms("prompt_eval_duration"), "eval_ms": ms("eval_duration"),
            "prompt_tok_s": rate("prompt_eval_count", "prompt_eval_duration"),
            "gen_tok_s": rate("eval_count", "eval_duration")}


# Prefix caching for HYBRID models. qwen3.5 is 24/32 recurrent (state-space) layers: its cache cannot be
# rewound to an arbitrary earlier token, so a prompt that shares an opening with the previous call but then
# differs is re-read from scratch (~15-20 tok/s on this CPU). The runtime CAN resume from the end of an
# evaluated prompt, so the shared opening is evaluated once ("primed") and each later call is sent in raw
# chat markup that continues exactly from it. Measured: 4 view calls 98 s -> 44 s of prompt reading,
# including the prime. Only enabled for model families whose chat markup was verified token-for-token.
PREFIX_CACHE_MODELS = ("qwen3.5",)
_MIN_PREFIX_CHARS = 200


def _chatml_head(system: str, prefix: str) -> str:
    return f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{prefix}"


def _chatml_full(system: str, prompt: str) -> str:
    # think=False on this family renders as an empty think block before the answer.
    return _chatml_head(system, prompt) + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"


class OllamaClient:
    def __init__(self, base_url: str, model: str, evidence_run_dir: str, timeout_s: int = 600,
                 max_calls: int = 0, stream: bool = False, profile: str | None = None):
        self.base = base_url.rstrip("/")
        self.model = model
        self.stream = stream          # stream tokens for live progress (same final accounting)
        self.profile = profile
        self.evidence_dir = evidence_run_dir
        self.timeout = timeout_s
        self.max_calls = max_calls   # 0 = unlimited; otherwise hard cap on total generate() calls
        os.makedirs(self.evidence_dir, exist_ok=True)
        self._n = 0
        # Shared-opening reuse (see PREFIX_CACHE_MODELS). Disable with env LF_PREFIX_CACHE=0.
        self.prefix_cache = (os.environ.get("LF_PREFIX_CACHE", "1") != "0"
                             and str(model).startswith(PREFIX_CACHE_MODELS))
        self._primed_key = None      # (system, prefix) whose evaluated state the runtime currently holds

    def _post(self, path: str, payload: dict) -> dict:
        data = json.dumps(payload).encode()
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode())

    def _post_stream(self, path: str, payload: dict, tag: str) -> dict:
        """NDJSON streaming: print progress, return a dict shaped like the non-stream response."""
        data = json.dumps(payload).encode()
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={"Content-Type": "application/json"})
        parts, n, t0, last, final = [], 0, time.time(), 0.0, {}
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            for line in r:
                line = line.strip()
                if not line:
                    continue
                chunk = json.loads(line.decode())
                if chunk.get("error"):
                    raise RuntimeError(chunk["error"])
                if chunk.get("response"):
                    parts.append(chunk["response"]); n += 1
                if chunk.get("done"):
                    final = chunk
                    break
                now = time.time()
                if now - last >= 5:
                    last = now
                    print(f"  [{tag}] streaming... ~{n} tok, {now - t0:.0f}s", flush=True)
        final = dict(final)
        final["response"] = "".join(parts)
        final["_streamed_chunks"] = n
        return final

    def version(self) -> str:
        with urllib.request.urlopen(self.base + "/api/version", timeout=10) as r:
            return json.loads(r.read().decode()).get("version", "")

    def generate(self, prompt: str, *, system: str | None = None, num_ctx: int = 4096,
                 num_predict: int | None = None, think: bool = False,
                 fmt: "str | dict | None" = "json", images: list[str] | None = None,
                 stop: list[str] | None = None, tag: str = "gen",
                 cache_prefix: str | None = None) -> dict:
        # fmt may be "json" (free JSON) OR a JSON-schema dict (schema-constrained decoding, verified
        # supported on this Ollama 0.40.16 build). A schema guarantees well-formed, bounded output.
        # stop: optional stop sequences — used to HALT generation the moment the model starts emitting
        # prohibited boilerplate (e.g. "<path d="), so a 4B model cannot burn the budget on it.
        # cache_prefix: the opening this call shares with its neighbours (see PREFIX_CACHE_MODELS).
        opts = {"num_ctx": num_ctx, "temperature": 0.2}
        if num_predict is not None:
            opts["num_predict"] = num_predict
        if stop:
            opts["stop"] = stop
        body = {"model": self.model, "prompt": prompt, "stream": bool(self.stream),
                "think": think, "options": opts, "keep_alive": "5m"}
        if system: body["system"] = system
        if fmt: body["format"] = fmt
        if images: body["images"] = images

        cache = None
        if (cache_prefix and self.prefix_cache and system and not images and not think
                and len(cache_prefix) >= _MIN_PREFIX_CHARS and prompt.startswith(cache_prefix)):
            key = (system, cache_prefix)
            primed = key == self._primed_key
            if not primed and (not self.max_calls or self._n + 2 <= self.max_calls):
                primed = self._prime(system, cache_prefix, num_ctx, tag)
            if primed:
                self._primed_key = key
                body["prompt"] = _chatml_full(system, prompt)
                body["raw"] = True
                body.pop("system", None); body.pop("think", None)
                cache = {"raw": True, "prefix_chars": len(cache_prefix)}
        if cache is None:
            self._primed_key = None   # an ordinary call replaces whatever the runtime had cached
        return self._send(body, tag, num_predict, images=images, system=system, cache=cache)

    def _prime(self, system: str, prefix: str, num_ctx: int, tag: str) -> bool:
        """Evaluate the shared opening once so later calls continue from it. A real model request:
        budget-checked, counted and recorded like any other (tag '<tag>_prime', kind 'cache_prime')."""
        body = {"model": self.model, "prompt": _chatml_head(system, prefix), "raw": True, "stream": False,
                "keep_alive": "5m", "options": {"num_ctx": num_ctx, "temperature": 0.2, "num_predict": 1}}
        r = self._send(body, f"{tag}_prime", 1, system=system, kind="cache_prime", stream=False)
        return not r["error"]

    def _send(self, body: dict, tag: str, num_predict, *, images=None, system=None, cache=None,
              kind: str | None = None, stream: bool | None = None) -> dict:
        if self.max_calls and self._n >= self.max_calls:
            raise BudgetError(f"inference-call budget exhausted ({self.max_calls} calls); "
                              f"refusing further generation (no silent extra calls).")
        self._n += 1
        t0 = time.time()
        err = None
        use_stream = self.stream if stream is None else stream
        body["stream"] = bool(use_stream)
        try:
            resp = (self._post_stream("/api/generate", body, tag) if use_stream
                    else self._post("/api/generate", body))
        except Exception as e:
            resp = {"response": "", "_error": str(e)}
            err = str(e)
        wall = time.time() - t0

        # Evidence: redacted request + response + timing. Images stored as length only.
        safe_body = dict(body)
        if images:
            safe_body["images"] = [f"<base64 {len(i)} chars>" for i in images]
        safe_body["prompt"] = redact(safe_body.get("prompt", ""))
        if "system" in safe_body:
            safe_body["system"] = redact(safe_body["system"])
        elif system and cache:
            # Raw continuation call: the system text is inside the rendered prompt; keep the logical
            # system message alongside so records stay inspectable and replay tools can read it.
            safe_body["logical_system"] = redact(system)
        record = {
            "index": self._n, "tag": tag, "profile": self.profile, "model": self.model,
            **({"kind": kind} if kind else {}), **({"cache": cache} if cache else {}),
            "at": datetime.now(timezone.utc).isoformat(),
            "request": safe_body,
            "response_text": redact(resp.get("response", "")),
            "error": err,
            "timing": {
                "wall_s": round(wall, 3),
                "load_ms": round((resp.get("load_duration", 0) or 0)/1e6),
                "prompt_tokens": resp.get("prompt_eval_count"),
                "gen_tokens": resp.get("eval_count"),
                "num_predict": num_predict,
                # Explicit stop reason from the runtime: "stop" (natural / stop-sequence), "length"
                # (hit num_predict cap). Recorded verbatim for honest accounting (requirement #9).
                "done_reason": resp.get("done_reason"),
                # Heuristic truncation flag: generation stopped because it hit the output cap, or
                # ollama reported a length stop. Incomplete code is caught downstream by validation.
                "truncated": bool(num_predict and (resp.get("eval_count") or 0) >= num_predict)
                             or (resp.get("done_reason") == "length"),
                "total_ms": round((resp.get("total_duration", 0) or 0)/1e6),
                # Split a call's time into reading the prompt vs generating tokens. Without these the
                # cause of slow runs (cold prompt evaluation, cache misses, decode decay) is invisible.
                **_rate_fields(resp),
            },
        }
        with open(os.path.join(self.evidence_dir, f"infer_{self._n:03d}_{tag}.json"),
                  "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2)
        return {"text": resp.get("response", ""), "error": err, "timing": record["timing"]}


class ReplayClient:
    """Zero-token replay of a recorded run: returns the model's recorded responses (infer_*.json) in the
    same order and with the same tags, so the CURRENT validators, composer and gates can be applied to
    exactly what the local model produced. Refuses if the call sequence diverges from the recording."""

    def __init__(self, recorded_run_dir: str, evidence_run_dir: str):
        import glob
        files = sorted(glob.glob(os.path.join(recorded_run_dir, "infer_*.json")))
        # Cache primes are runtime warm-ups, not answers the flow asked for: never replay them.
        self.records = [r for r in (json.load(open(f, encoding="utf-8")) for f in files)
                        if r.get("kind") != "cache_prime"]
        if not self.records:
            raise ValueError(f"no infer_*.json records in {recorded_run_dir}")
        self.evidence_dir = evidence_run_dir
        self.model = self.records[0].get("model") or self.records[0]["request"].get("model")
        self._n = 0

    def version(self) -> str:
        return "replay"

    def generate(self, prompt: str, *, tag: str = "gen", **kw) -> dict:
        if self._n >= len(self.records):
            raise BudgetError("replay exhausted: the current flow needs more calls than were recorded")
        rec = self.records[self._n]
        self._n += 1
        if rec.get("tag") != tag:
            raise ValueError(f"replay diverged at call {self._n}: recorded {rec.get('tag')!r}, flow asked {tag!r}")
        timing = dict(rec["timing"]); timing["replayed"] = True
        with open(os.path.join(self.evidence_dir, f"replay_{self._n:03d}_{tag}.json"), "w", encoding="utf-8") as f:
            json.dump({"replayed_from": rec.get("at"), "tag": tag, "response_text": rec["response_text"],
                       "original_timing": rec["timing"]}, f, indent=2)
        return {"text": rec["response_text"], "error": None, "timing": timing}
