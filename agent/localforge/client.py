"""Ollama HTTP client for the LocalForge agent, with evidence capture + redaction."""
from __future__ import annotations
import json, os, time, urllib.request
from datetime import datetime, timezone
from .core import redact, BudgetError

class OllamaClient:
    def __init__(self, base_url: str, model: str, evidence_run_dir: str, timeout_s: int = 600,
                 max_calls: int = 0):
        self.base = base_url.rstrip("/")
        self.model = model
        self.evidence_dir = evidence_run_dir
        self.timeout = timeout_s
        self.max_calls = max_calls   # 0 = unlimited; otherwise hard cap on total generate() calls
        os.makedirs(self.evidence_dir, exist_ok=True)
        self._n = 0

    def _post(self, path: str, payload: dict) -> dict:
        data = json.dumps(payload).encode()
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode())

    def version(self) -> str:
        with urllib.request.urlopen(self.base + "/api/version", timeout=10) as r:
            return json.loads(r.read().decode()).get("version", "")

    def generate(self, prompt: str, *, system: str | None = None, num_ctx: int = 4096,
                 num_predict: int | None = None, think: bool = False,
                 fmt: "str | dict | None" = "json", images: list[str] | None = None,
                 stop: list[str] | None = None, tag: str = "gen") -> dict:
        # fmt may be "json" (free JSON) OR a JSON-schema dict (schema-constrained decoding, verified
        # supported on this Ollama 0.40.16 build). A schema guarantees well-formed, bounded output.
        # stop: optional stop sequences — used to HALT generation the moment the model starts emitting
        # prohibited boilerplate (e.g. "<path d="), so a 4B model cannot burn the budget on it.
        opts = {"num_ctx": num_ctx, "temperature": 0.2}
        if num_predict is not None:
            opts["num_predict"] = num_predict
        if stop:
            opts["stop"] = stop
        body = {"model": self.model, "prompt": prompt, "stream": False,
                "think": think, "options": opts, "keep_alive": "5m"}
        if system: body["system"] = system
        if fmt: body["format"] = fmt
        if images: body["images"] = images

        if self.max_calls and self._n >= self.max_calls:
            raise BudgetError(f"inference-call budget exhausted ({self.max_calls} calls); "
                              f"refusing further generation (no silent extra calls).")
        self._n += 1
        t0 = time.time()
        err = None
        try:
            resp = self._post("/api/generate", body)
        except Exception as e:
            resp = {"response": "", "_error": str(e)}
            err = str(e)
        wall = time.time() - t0

        # Evidence: redacted request + response + timing. Images stored as length only.
        safe_body = dict(body)
        if images:
            safe_body["images"] = [f"<base64 {len(i)} chars>" for i in images]
        safe_body["prompt"] = redact(safe_body.get("prompt", ""))
        if system:
            safe_body["system"] = redact(system)
        record = {
            "index": self._n, "tag": tag,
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
            },
        }
        with open(os.path.join(self.evidence_dir, f"infer_{self._n:03d}_{tag}.json"),
                  "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2)
        return {"text": resp.get("response", ""), "error": err, "timing": record["timing"]}
