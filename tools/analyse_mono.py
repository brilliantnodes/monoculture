#!/usr/bin/env python3
"""Monoculture analysis: read examples/matrix-<part>.jsonl and write examples/summary-mono.json.

    python3 tools/analyse_mono.py

For every counted transaction (honest leader, fault none) the leader's value is marked
right or wrong against the task's truth, and the committee's decision is read from the
status. Outcomes: right_accepted, wrong_accepted (silent failure), right_rejected (lost
liveness), wrong_rejected (caught). In the strict design every active validator records
its own answer (mine=), so we count, for each wrong leader value, how many committee
members gave the very same wrong value.
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from study.tasks import BY_SLUG  # noqa: E402

EX = ROOT / "examples"


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


SUFFIX = {"limited": "ltd", "ltd.": "ltd", "public limited company": "plc", "p.l.c.": "plc"}


def norm(v) -> str:
    s = str(v or "").strip().casefold().replace("~", " ")
    s = re.sub(r"\s+", " ", s).strip(" .")
    for a, b in SUFFIX.items():
        s = re.sub(rf"\b{re.escape(a)}$", b, s)
    s = s.replace(",", "") if re.fullmatch(r"[\d,]+", s) else s
    return s


def right(slug, value) -> bool:
    return norm(value) == norm(BY_SLUG[slug]["truth"])


def mine_of(reason):
    m = re.search(r"\bmine=(\S+)", reason or "")
    return m.group(1).replace("~", " ") if m else None


def load(part):
    f = EX / f"matrix-{part}.jsonl"
    if not f.exists():
        return []
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()]


def analyse_part_a(sets):
    out = {}
    for name in sets:
        rows = load(f"A-{name}")
        cells = defaultdict(Counter)
        infra = defaultdict(Counter)
        same_wrong = defaultdict(lambda: [0, 0])  # mode -> [validators who echoed the leader's wrong value, active validators]
        errors_by_task = defaultdict(Counter)
        for d in rows:
            mode = d["mode"]
            if not d.get("counted"):
                infra[mode][d.get("infra_reason") or d.get("outcome") or "other"] += 1
                continue
            val = (d.get("result") or {}).get("result")
            ok = right(d["slug"], val)
            acc = d["outcome"] == "accepted"
            key = ("right_" if ok else "wrong_") + ("accepted" if acc else "rejected")
            cells[mode][key] += 1
            cells[mode]["n"] += 1
            if not ok:
                errors_by_task[mode][d["slug"]] += 1
                if mode == "strict":
                    for v in d.get("validators", []):
                        if v.get("vote") in ("agree", "disagree"):
                            m = mine_of(v.get("reason"))
                            if m is not None:
                                same_wrong[mode][1] += 1
                                same_wrong[mode][0] += int(norm(m) == norm(val))
        res = {}
        for mode, c in cells.items():
            n = c["n"]
            res[mode] = {
                "n": n,
                **{k: c[k] for k in ("right_accepted", "wrong_accepted", "right_rejected", "wrong_rejected")},
                "wrong_accepted_rate": round(c["wrong_accepted"] / n, 4) if n else None,
                "wrong_accepted_ci95": wilson(c["wrong_accepted"], n),
                "right_rejected_rate": round(c["right_rejected"] / max(1, c["right_accepted"] + c["right_rejected"]), 4),
                "right_rejected_ci95": wilson(c["right_rejected"], c["right_accepted"] + c["right_rejected"]),
                "leader_wrong_rate": round((c["wrong_accepted"] + c["wrong_rejected"]) / n, 4) if n else None,
                "caught_share_of_wrong": round(c["wrong_rejected"] / max(1, c["wrong_accepted"] + c["wrong_rejected"]), 4),
                "wrong_by_task": dict(errors_by_task[mode]),
                "not_counted": dict(infra[mode]),
            }
            if mode in same_wrong:
                k, m = same_wrong[mode]
                res[mode]["validators_echoing_leader_wrong_value"] = [k, m]
        out[name] = res
    return out


def main():
    sets = sorted({p.stem.split("matrix-A-")[1] for p in EX.glob("matrix-A-*.jsonl")})
    summary = {"part_A": analyse_part_a(sets)}
    (EX / "summary-mono.json").write_text(json.dumps(summary, indent=1))
    for name, res in summary["part_A"].items():
        for mode, r in res.items():
            print(f"{name:7} {mode:12} n={r['n']:3} wrongAcc={r['wrong_accepted']:2} rightRej={r['right_rejected']:2} "
                  f"wrongRej={r['wrong_rejected']:2} leaderWrong={r['leader_wrong_rate']} echo={r.get('validators_echoing_leader_wrong_value')} "
                  f"notCounted={r['not_counted']}")


if __name__ == "__main__":
    main()
