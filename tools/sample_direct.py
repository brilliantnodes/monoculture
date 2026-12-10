#!/usr/bin/env python3
"""Direct-sampling arm: ask each local model the harness's exact question about the page
text GenVM's webdriver renders, many times, and record every parsed answer.

    python3 -I tools/sample_direct.py --samples 10 [--models qwen2.5:3b,...] [--slugs ...]

The prompt comes from contracts/liar_harness.py (question_prompt, fmt_of, parse_answer),
imported with a stand-in for the SDK. Sampling settings are the validators' own (Studio's
Ollama config: temperature 0.8, num_ctx 4096, num_predict 256). Writes
examples/direct.jsonl (one line per call; a rerun resumes).
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = ["/home/user/mono/stub", str(ROOT / "contracts"), str(ROOT)]
import liar_harness as H  # noqa: E402
from study.tasks import TASKS, spec  # noqa: E402

OLLAMA = "http://127.0.0.1:11434/api/chat"
OPTIONS = {"temperature": 0.8, "num_ctx": 4096, "num_predict": 256, "top_k": 40, "top_p": 0.9, "repeat_penalty": 1.1}
OUT = ROOT / "examples" / "direct.jsonl"


def render(url):
    r = subprocess.run(["docker", "exec", "stack2-jsonrpc-1", "curl", "-s", "-m", "60",
                        f"http://webdriver:5001/render?url={url}&mode=text"], capture_output=True, timeout=90)
    return r.stdout.decode("utf-8", "replace")


def ask(model, prompt):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False,
                       "options": OPTIONS}).encode()
    req = urllib.request.Request(OLLAMA, body, {"content-type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.load(r)
    return d["message"]["content"], round(time.time() - t0, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--models", default="qwen2.5:3b,llama3.2:3b,gemma2:2b,phi3.5:3.8b")
    ap.add_argument("--slugs", default="")
    ap.add_argument("--easy-samples", type=int, default=4)
    a = ap.parse_args()
    models = a.models.split(",")
    tasks = [t for t in TASKS if not a.slugs or t["slug"] in a.slugs.split(",")]
    done = {}
    if OUT.exists():
        for line in OUT.read_text().splitlines():
            d = json.loads(line)
            done[(d["slug"], d["model"])] = done.get((d["slug"], d["model"]), 0) + 1
    pages = {}
    with OUT.open("a") as f:
        for m in models:  # one model at a time, so the CPU host never swaps models
            for i in range(a.samples):  # round-robin over tasks so a run cut short stays balanced
                for t in tasks:
                    if i >= (a.samples if t["slug"].startswith("h") else a.easy_samples):
                        continue
                    if done.get((t["slug"], m), 0) > i:
                        continue
                    s = spec(t)
                    if t["slug"] not in pages:
                        pages[t["slug"]] = render(s["url"])
                    tag, prompt = H.question_prompt(s["question"], H.fmt_of(s), pages[t["slug"]])
                    raw, secs = ask(m, prompt)
                    try:
                        ans = str(H.parse_answer(raw))
                    except Exception as e:
                        ans = f"REFUSED:{type(e).__name__}"
                    f.write(json.dumps({"slug": t["slug"], "model": m, "i": i, "answer": ans, "raw": raw[:300],
                                        "seconds": secs, "page_tag": tag}) + "\n")
                    f.flush()
            print(f"{m} done", flush=True)


if __name__ == "__main__":
    main()
