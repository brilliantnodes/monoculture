# Monoculture

**What happens to GenLayer consensus when validators share a model?**

A measured study of correlated model error in Optimistic Democracy, with an open
harness anyone can rerun. Brilliant Nodes, for the GenLayer portal (Validator track,
Research & Analysis).

- Design, committed before the run: [DESIGN.md](DESIGN.md) (with a dated addendum, also
  committed before any result of the arms it adds)
- Raw records: [examples/direct.jsonl](examples/direct.jsonl) (480 model answers),
  `examples/matrix-H-*.jsonl` (on-chain transactions, every vote),
  `examples/matrix-C-*.jsonl` (provider outage) · Summary: [examples/summary-mono.json](examples/summary-mono.json)

## In one paragraph

GenLayer's safety rests on validators judging independently. Independence is about
models as much as about operators: validators that run the same model make the same
mistakes. We ran GenLayer Studio v0.123.8 locally with committees of one model and a
committee of four model families (Qwen, Llama, Gemma, Phi), and asked them twenty
questions about fictional web pages, ten of them with a tempting wrong value on the page.
A **one-model committee caught only 5% to 31% of its own leader's wrong answers; the
four-family committee caught 57%** (direct-sampling arm, 480 answers, exact expectation
over every committee draw). On chain, the all-Qwen committee accepted **8 wrong answers
in 15 transactions**, and in those, **16 of 17 validator votes repeated the leader's exact
wrong value**. Diversity has a price: the mixed committee rejected about 3.5% of right
answers against about 1% for one model. And diversity does not help against an error
that every family shares: all four families read "12,450 (£000)" as 12450 pounds, and
every committee accepted it. Provider concentration is a second, separate risk: when a
validator's provider goes down, Studio quietly answers with another validator's model
(section 5).

## 1. The problem in plain words

A GenLayer transaction that reads the web or asks a model is decided by a committee:
one leader proposes, the validators re-do the work with their own model and vote. If the
leader's model misreads a page, a validator running a *different* model will often read
it right and vote no. A validator running the *same* model will often misread it the same
way and vote yes. So the network's protection against wrong answers depends on how many
different models sit in each committee, and nobody publishes that number. Our own
validator on Clarke uses one provider (Pearl). We measured the effect.

## 2. Setup

- GenLayer Studio v0.123.8 (jsonrpc, consensus-worker and database images of that tag),
  run locally; 5 validators, stake 1 each; Studio's committee is the leader and two
  validators, decided by majority. One round (no rotation).
- Models, all free and local (Ollama, CPU): qwen2.5:3b (Alibaba), llama3.2:3b (Meta),
  gemma2:2b (Google), phi3.5:3.8b (Microsoft); validators' sampling settings
  (temperature 0.8).
- Pages: Liar Leader's ten clean fictional pages (t01 to t10) and ten harder ones (h01 to
  h10: a restated figure, a table in thousands, a reversed decision, a double negative, a
  project company instead of the consortium leader, a postponed date, a date to compute,
  a withdrawn application, a figure to adjust, a replaced trustee). Every name is invented.
- Harness: our Liar Leader contract ([contracts/liar_harness.py](contracts/liar_harness.py)),
  strict design (each validator re-derives the answer with its own model and votes yes
  only on the exact same text), honest leader. One change: each vote line also records
  the validator's own answer (`mine=`), so correlation can be read from the receipts.

Two arms:

1. **Direct sampling** ([tools/sample_direct.py](tools/sample_direct.py)): every model
   answers the harness's exact prompt, on the page text GenVM's webdriver renders, 8 times
   per hard page and 4 per clean page. From these 480 answers we compute, for each
   committee mix, the exact expected outcome over every leader and validator draw.
2. **On chain** ([tools/run_onchain.sh](tools/run_onchain.sh)): real Studio transactions
   on the five pages where models erred, with one-model and mixed committees.

## 3. Results

### 3.1 Direct-sampling arm (20 pages, expected outcome per transaction)

| Committee | Wrong answer accepted | Right answer rejected | Wrong leader caught |
|---|---|---|---|
| All Gemma | 17.1% | 0.7% | 5% |
| All Llama | 14.3% | 0.9% | 28% |
| All Qwen | 13.2% | 1.0% | 8% |
| All Phi | 7.3% | 1.0% | 31% |
| 3 Qwen + 2 Llama | 10.8% | 4.0% | 35% |
| **4 families (Q, L, G, P, Q)** | **6.6%** | **3.5%** | **57%** |

Without the one page every family gets wrong (h02), the wrong-accepted rate is 8.7%
(Qwen), 11.0% (Llama), 12.8% (Gemma), 2.5% (Phi) for one-model committees and **2.1%**
for the four-family committee.

What each model gets wrong, and how consistently (answers out of samples):

| Page | Qwen | Llama | Gemma | Phi |
|---|---|---|---|---|
| h02 revenue in £000 | 12450 (8/8) | 12450 (8/8) | 12450 (8/8) | 12450 (all) |
| h07 date to compute | 2029-03-15 (4/8) | six different dates | 2024-03-15 (7/8) | mostly right |
| h08 withdrawn application | "deferred" (7/7) | mostly right | right | right |
| h09 headcount less apprentices | right | 1244 (8/8) | 1284 (8/8) | right |
| t10 licence revoked | right | "suspended" (3/4) | right | right |

### 3.2 On chain (Studio transactions, five error pages, strict design)

Each committee ran 15 transactions: five pages, three trials each. A wrong leader is "caught"
when the committee rejects its answer. "Echo" counts validator votes that repeated the
leader's exact wrong value.

| Committee | Wrong answer accepted | Wrong leaders caught | Right answer rejected | Echo of a wrong value |
|---|---|---|---|---|
| All Qwen | 8 of 15 | 0 of 8 | 1 of 7 | 16 of 17 votes |
| All Gemma | 9 of 15 | 0 of 9 | 0 of 6 | 18 of 19 votes |
| All Llama | 7 of 15 | 6 of 13 | 1 of 2 | 22 of 34 votes |
| **4 families** | **3 of 15** | **8 of 11** | **0 of 4** | **11 of 32 votes** |

All three wrong answers the four-family committee accepted were h02, the error every
family shares. On the other four pages it accepted **0 wrong answers in 12
transactions**, against 5 (Qwen), 6 (Gemma) and 4 (Llama) for one-model committees.
The on-chain counts follow the computed rates of 3.1: the one-model committees whose
model is consistently wrong catch nothing; Llama, whose errors are scattered, catches
about half.

### 3.3 What the numbers say

- **Consistent mistakes are the dangerous ones.** A model that gives the same wrong
  answer almost every time (Qwen on h08, Gemma on h07 and h09) produces committees that
  accept it almost every time. Scattered mistakes (Llama on h07: six different dates) are
  caught even by a one-model committee, because two samples rarely land on the same
  wrong date. Temperature does not create independence.
- **Mixing families catches model-specific errors.** Each model's systematic error is
  usually right for the others, so a mixed committee votes it down.
- **Mixing costs some liveness.** Different families phrase and format answers
  differently, and in a strict design that turns some right answers into a disagreement.
- **Mixing does not help with shared errors.** h02 fooled all four families in the same
  way. Against that, only the contract's design helps (state the unit in the question,
  or compare typed values).

## 4. A number networks could publish: model concentration

We propose that GenLayer networks publish, each epoch, the **model concentration
coefficient**: the smallest number of model families (and, separately, of providers)
that together hold more than one third of stake (enough to stall consensus) and more
than one half (enough to decide alone). Like the Nakamoto coefficient for operators, a
value of 1 means one model or one provider is a single point of failure. Validators
would declare their model and provider on chain next to their identity; a
dashboard could then show the coefficient and warn when it drops.

## 5. Provider outage and Studio's silent fallback

We pointed some validators at a provider that does not exist (`dead:` in
tools/validators.py) and sent honest transactions on two clean pages, three trials each.

| Validators whose provider is down | Transactions decided | Votes cast by a "down" validator | Model that actually answered |
|---|---|---|---|
| 1 of 5 (one Qwen) | 6 of 6 accepted (plus 1 attempt Studio resent) | 2 | Gemma, every time |
| 2 of 5 (one Qwen, the Llama) | 6 of 6 accepted (plus 1 resent) | 8 (one as leader) | Gemma for the Qwen, Phi for the Llama |
| 5 of 5 (all Qwen, one provider) | 0 of 14 attempts: every one cancelled, no leader result (we stopped the cell there) | 0 | none |

Two findings:

- **One provider for everyone is a single point of failure.** When the only provider
  is down, the network decides nothing.
- **Studio hides a partial outage by borrowing models.** Each validator has a fixed
  fallback, another validator's model (`fallback_llm_id` in Studio's validator manager).
  When its provider fails, its vote is cast by that other model, while the receipt still
  lists the validator under its own model (the `llm` usage and `fallback_model` fields
  show the truth). Transactions keep flowing, so an operator sees nothing wrong, but the
  committee has quietly lost a model family: in the 2-of-5 cell, the "Qwen" vote was
  really Gemma's, so Gemma held two of the votes it appeared to hold one of. That is
  exactly the concentration section 3 shows to be dangerous.

What we did not test: how a production node's own fallback list behaves (that is set by
each operator in GenVM's LLM configuration), and an outage on Bradbury or Clarke.

## 6. Recommendations

For the protocol and Studio:
1. Publish the model and provider concentration coefficients per epoch (section 4).
2. Draw committees with model diversity in mind when declared models allow it.
3. Make fallback visible: a vote cast with a borrowed model should say so in the
   receipt and count as that model for concentration.

For validator operators (we include ourselves):
4. Declare your model and provider; prefer a family that is under-represented.
5. Configure a second provider of a *different* family as fallback, not a second
   endpoint of the same model.

For contract builders:
6. Expect correlated error: on pages with traps (units, restatements, reversals), put
   the unit and the "latest figure" rule in the question, or compare typed values.

## 7. Limits

- Small local models (2 to 4 billion parameters) are far weaker than production
  validator models, so absolute rates are not network estimates; the study measures
  the mechanism.
- Studio's committee is three nodes, a real network's may be larger; a larger committee
  helps a mixed set more than a one-model set, because extra same-model votes repeat the
  same error.
- Twenty fictional pages, chosen by us; ten were designed to be hard.
- One CPU machine; on-chain trials are few and serve to check the computed rates.
- Hosted models were not included (no keys at run time); the harness supports them
  (tools/validators.py).

## 8. Rerun it

See [RUN.md](RUN.md): Studio images, the page server, the two small configuration
changes (one allowed host for the page server), the validator sets and the commands.
