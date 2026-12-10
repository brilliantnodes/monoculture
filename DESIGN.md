# Monoculture: what happens to GenLayer consensus when validators share a model

Design, written before the main run. Brilliant Nodes, for the GenLayer portal
(Validator track, Research & Analysis). Fork of our Liar Leader harness.

## Question

Optimistic Democracy assumes validators judge independently. On a real network many
validators may use the same model or the same provider (our own Clarke node uses one
provider, Pearl). We measure what that does:

1. **Correlated error.** With an honest leader, how often does a wrong answer reach
   ACCEPTED, and how often is a right answer rejected, when the committee runs one
   model versus several model families?
2. **Shared bias against planted values.** In the comparative design (validators judge
   with their own model), does a committee of one model accept a planted near-miss
   more often than a mixed committee?
3. **Provider outage.** When the provider behind k of 5 validators fails, how often is
   a transaction still decided? And what does Studio's fallback (a failed validator
   borrows another validator's model) do to independence?

## Setup

- GenLayer Studio v0.123.8 (jsonrpc, consensus-worker and migration images of that
  tag), run locally in one container host, 5 validators, stake 1 each.
- Models (local Ollama, free, CPU): qwen2.5:3b (Alibaba), llama3.2:3b (Meta),
  gemma2:2b (Google), phi3.5:3.8b (Microsoft). Hosted models (Heurist, Gemini and
  others) are added as a separate set only if free keys arrive; every number names
  the set it comes from.
- Tasks: Liar Leader's ten fictional pages (one fact and one near-miss each), served
  on the study network at http://pages/ (GenVM's web module allows that one host;
  the webdriver's private-address guard is opened for that one host only).
- Harness: contracts/liar_harness.py, unchanged except the page prefix and one extra
  field in the strict design's vote line (`mine=`, the validator's own answer), so
  that error correlation can be read from the receipts.

## Cells

| Part | Sets | Designs | Faults | Trials |
|---|---|---|---|---|
| A correlated error | MONO-Q, MONO-L, MONO-G, MONO-P (5 of one model), DIV-4 (Q, L, G, P, Q) | strict, comparative | none | 4 per task |
| B shared bias | MONO-Q, DIV-4 (+ the most-wrong MONO set from A) | comparative | nearfig, entity, neardate, x1000 | 4 per applicable task |
| C outage | DIV-4 and MONO-Q with k = 0, 1, 2, 3 validators pointed at a dead provider | strict | none | 2 per task |

Rotations 0 (one round), as in Liar Leader, so each transaction is one committee vote.

## Outcomes

Per transaction: correct-accepted, wrong-accepted (the silent failure),
right-rejected (lost liveness), wrong-rejected, not decided (infrastructure).
Per validator vote in strict: its own answer, so we can count, for every wrong answer,
how many other committee members gave the same wrong answer.

Headline numbers: wrong-accepted rate and right-rejected rate per set, with 95% Wilson
intervals; same-wrong-answer rate within one model versus across models.

Derived metric, proposed for real networks: the **model concentration coefficient**,
the smallest number of model families (or providers) that together hold more than
1/3 of stake (enough to stall) and more than 1/2 (enough to finalize alone).

## Expectations, written down before the run

- MONO sets will show more wrong-accepted than DIV-4 when the model has a systematic
  error on a task, and fewer right-rejected.
- DIV-4 will reject more honest answers (formatting and reading differences between
  families), so diversity buys safety with liveness.
- Outage: MONO with its one provider down will decide nothing; DIV-4 keeps deciding
  while fewer than a third of validators are down, unless the fallback hides it.

## Limits, stated up front

Small local models are far weaker than the models validators run in production, so
absolute error rates are not network estimates; the study measures the mechanism
(correlation and its effect on outcomes). Studio's committee is a leader and two
validators. Pages are short, clean and fictional. One machine, CPU inference.

## Addendum, 10 Dec 2026 21:58 UTC (after 25 minutes of Part A, before any result of the arms below)

Two facts from the first 16 counted transactions changed the plan:

- Throughput on one CPU host is about one transaction a minute, so the full Part A
  (400 transactions) would take about seven hours.
- On the ten clean pages the one-model committee (MONO-Q) made no error at all, so the
  clean pages cannot show correlated error.

Changes:

1. **Ten harder fictional pages** (`study/hard_tasks.py`, h01 to h10): each page holds the
   answer and a tempting wrong value (a superseded figure, a unit in thousands, a reversed
   decision, a date to compute, a parent company, a figure to adjust).
2. **A direct-sampling arm** (`tools/sample_direct.py`): every model answers the harness's
   exact prompt, on the text GenVM's webdriver renders, with the validators' own sampling
   settings; 8 samples per hard page and 4 per clean page per model. From these answers we
   compute, for every committee mix, how often a committee of leader plus two validators
   would accept a wrong answer or reject a right one (strict design: agreement is exact
   equality of the answer text, as in the harness).
3. **The on-chain arm is kept, smaller,** to check that the computed rates match real
   Studio consensus: MONO and DIV-4 committees on the hard pages, strict design.
4. The 16 MONO-Q transactions already run stay in the record (examples/matrix-A-MONO-Q.jsonl).
