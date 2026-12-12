#!/usr/bin/env python3
"""M10.6 — local visual-critique capability test.

Sends deliberate-defect screenshots to the local vision model and checks whether it names the known
defect. Records correct detections, misses, and false positives. Vision feedback is ADVISORY only.

Run (after make_vision_fixtures.ps1):  py -3.10 benchmark\\vision_critique.py
"""
import base64, json, os, time, urllib.request

BASE = os.environ.get("LF_BASEURL", "http://127.0.0.1:11435")
MODEL = os.environ.get("LF_MODEL", "qwen3.5:4b-q4_K_M")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, "benchmark", "fixtures", "vision")
OUT = os.path.join(ROOT, "evidence", "vision")
os.makedirs(OUT, exist_ok=True)

PROMPT = ("You are a UI reviewer. Look at this screenshot of a web UI and list any VISUAL problems you "
          "see, considering: text contrast/legibility, alignment, spacing consistency, visual hierarchy, "
          "and text overflow/clipping. If it looks fine, say 'no issues'. Be specific and concise.")

def post(path, payload, timeout=240):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def critique(b64):
    body = {"model": MODEL, "prompt": PROMPT, "images": [b64], "stream": False, "think": False,
            "options": {"num_ctx": 4096, "temperature": 0, "num_predict": 160}}
    t0 = time.time()
    r = post("/api/generate", body)
    return r.get("response", ""), round(time.time() - t0, 1)

def main():
    manifest = json.load(open(os.path.join(FIX, "manifest.json"), encoding="utf-8-sig"))
    results = []
    tp = fn = fp = tn = 0
    for name, info in manifest.items():
        path = os.path.join(FIX, name)
        if not os.path.exists(path):
            continue
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        resp, secs = critique(b64)
        low = resp.lower()
        kws = [k.lower() for k in info.get("keywords", [])]
        is_control = len(kws) == 0
        says_fine = ("no issue" in low or "looks fine" in low or "no problem" in low)
        if is_control:
            # false positive if it claims a real defect (ignoring 'no issues')
            claimed = any(w in low for w in ("contrast", "align", "spacing", "hierarchy", "overflow",
                                             "clipped", "truncat")) and not says_fine
            fp += 1 if claimed else 0
            tn += 0 if claimed else 1
            detected = None
        else:
            detected = any(k in low for k in kws)
            tp += 1 if detected else 0
            fn += 0 if detected else 1
        results.append({"image": name, "known_defect": info["defect"], "detected": detected,
                        "control": is_control, "seconds": secs, "model_response": resp.strip()[:600]})
        print(f"- {name}: known='{info['defect']}' detected={detected} ({secs}s)")

    summary = {"model": MODEL, "defect_images": tp + fn, "correct_detections": tp, "missed": fn,
               "control_false_positives": fp, "control_clean": tn,
               "note": "Advisory only; small-model vision is not objective proof of design quality."}
    out = {"summary": summary, "results": results}
    with open(os.path.join(OUT, "vision_critique.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print("\nSUMMARY:", json.dumps(summary))
    print("wrote", os.path.join(OUT, "vision_critique.json"))

if __name__ == "__main__":
    main()
