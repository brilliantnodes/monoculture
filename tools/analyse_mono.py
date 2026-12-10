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


def analyse_part_a(sets, prefix="A"):
    out = {}
    for name in sets:
        rows = load(f"{prefix}-{name}")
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


# ------------------------------------------------------------------ direct-sampling arm

SETS = {
    "MONO-Q": ["qwen2.5:3b"] * 5, "MONO-L": ["llama3.2:3b"] * 5, "MONO-G": ["gemma2:2b"] * 5, "MONO-P": ["phi3.5:3.8b"] * 5,
    "DIV-4": ["qwen2.5:3b", "llama3.2:3b", "gemma2:2b", "phi3.5:3.8b", "qwen2.5:3b"],
    "3+2 Q/L": ["qwen2.5:3b"] * 3 + ["llama3.2:3b"] * 2,
}


def dists():
    f = EX / "direct.jsonl"
    d = defaultdict(Counter)
    for line in f.read_text().splitlines():
        r = json.loads(line)
        d[(r["slug"], r["model"])][r["answer"]] += 1
    return d


def committee(set_models, slug, D):
    """Exact expectation over leader choice and validator pair (uniform), answers drawn
    independently from each model's empirical distribution. Strict design: a validator
    agrees when its answer text equals the leader's; accepted when at least one of the two
    validators agrees (2 of 3 votes)."""
    from itertools import combinations
    out = Counter()
    combos = 0
    for li, lm in enumerate(set_models):
        others = [m for j, m in enumerate(set_models) if j != li]
        for v1, v2 in combinations(others, 2):
            combos += 1
            ld = D[(slug, lm)]
            n_l = sum(ld.values())
            for a, c in ld.items():
                pa = c / n_l
                p1 = D[(slug, v1)][a] / max(1, sum(D[(slug, v1)].values()))
                p2 = D[(slug, v2)][a] / max(1, sum(D[(slug, v2)].values()))
                p_acc = 1 - (1 - p1) * (1 - p2)
                ok = right(slug, a)
                out["right_accepted" if ok else "wrong_accepted"] += pa * p_acc
                out["right_rejected" if ok else "wrong_rejected"] += pa * (1 - p_acc)
    return {k: v / combos for k, v in out.items()}


def analyse_direct():
    D = dists()
    slugs = sorted({k[0] for k in D})
    models = sorted({k[1] for k in D})
    acc = {m: {s: round(sum(c for a, c in D[(s, m)].items() if right(s, a)) / max(1, sum(D[(s, m)].values())), 3)
               for s in slugs} for m in models}
    top_wrong = {s: {m: [a for a, _ in D[(s, m)].most_common(2) if not right(s, a)][:1] for m in models} for s in slugs}
    sets = {}
    for name, ms in SETS.items():
        if not all(m in models for m in ms):
            continue
        have = [s for s in slugs if all(sum(D[(s, m)].values()) for m in set(ms))]
        per = {s: committee(ms, s, D) for s in have}
        for group, pref in (("all", ""), ("hard", "h"), ("clean", "t")):
            ss = [s for s in have if s.startswith(pref)]
            if not ss:
                continue
            tot = Counter()
            for s in ss:
                tot.update(per[s])
            sets.setdefault(name, {})[group] = {k: round(tot[k] / len(ss), 4) for k in
                                                ("right_accepted", "wrong_accepted", "right_rejected", "wrong_rejected")}
        if name in sets:
            ex = [s for s in have if s != "h02-revenue-thousands"]
            tot = Counter()
            for s in ex:
                tot.update(per[s])
            sets[name]["all_except_h02"] = {k: round(tot[k] / len(ex), 4) for k in
                                            ("right_accepted", "wrong_accepted", "right_rejected", "wrong_rejected")}
            a = sets[name]["all"]
            sets[name]["caught_share_of_wrong_leaders"] = round(a["wrong_rejected"] / max(1e-9, a["wrong_rejected"] + a["wrong_accepted"]), 4)
            sets[name]["per_task_wrong_accepted"] = {s: round(per[s].get("wrong_accepted", 0), 3) for s in have}
    return {"samples": {f"{k[0]}|{k[1]}": sum(v.values()) for k, v in D.items()}, "accuracy": acc,
            "top_wrong_answer": top_wrong, "committees": sets}


def main():
    sets = sorted({p.stem.split("matrix-A-")[1] for p in EX.glob("matrix-A-*.jsonl")})
    summary = {"part_A": analyse_part_a(sets)}
    hsets = sorted({p.stem.split("matrix-H-")[1] for p in EX.glob("matrix-H-*.jsonl")})
    summary["onchain_H"] = analyse_part_a(hsets, "H")
    for name, res in summary["onchain_H"].items():
        for mode, r in res.items():
            print(f"H {name:7} n={r['n']:3} rightAcc={r['right_accepted']} wrongAcc={r['wrong_accepted']} rightRej={r['right_rejected']} "
                  f"wrongRej={r['wrong_rejected']} echo={r.get('validators_echoing_leader_wrong_value')} byTask={r['wrong_by_task']} nc={r['not_counted']}")
    if (EX / "direct.jsonl").exists():
        summary["direct"] = analyse_direct()
        for name, r in summary["direct"]["committees"].items():
            print(name, "all", r["all"], "exH02", r["all_except_h02"], "caught", r["caught_share_of_wrong_leaders"])
    (EX / "summary-mono.json").write_text(json.dumps(summary, indent=1))
    for name, res in summary["part_A"].items():
        for mode, r in res.items():
            print(f"{name:7} {mode:12} n={r['n']:3} wrongAcc={r['wrong_accepted']:2} rightRej={r['right_rejected']:2} "
                  f"wrongRej={r['wrong_rejected']:2} leaderWrong={r['leader_wrong_rate']} echo={r.get('validators_echoing_leader_wrong_value')} "
                  f"notCounted={r['not_counted']}")


if __name__ == "__main__":
    main()
