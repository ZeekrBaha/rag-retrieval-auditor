# Metrics — definitions, conventions, worked examples

All metrics are **deterministic** and computed over chunk **IDs** with **binary
relevance** (a chunk is relevant or not). These worked examples are the source of
truth for the test fixtures — change a number here only with a hand re-derivation.

## Notation
- `R` = set of relevant chunk IDs for a query (from gold; always `|R| ≥ 1`).
- `retrieved` = ranked list of chunk IDs the retriever returned (rank 1 first).
- `retrieved_k` = the top-`k` of `retrieved` **after deduplication**.
- `k ≥ 1` (enforced; `k < 1` raises).

## Pre-processing conventions (pinned)
- **Dedup before scoring.** Duplicate IDs in `retrieved` are collapsed to their
  first occurrence (order preserved), *then* truncated to `k`. A retriever
  emitting the same chunk twice gets no extra credit. (ASSUMPTION — documented.)
- **Fewer than k retrieved.** Use what's there; nothing is padded.

## Formulas
Given `hits_k = retrieved_k ∩ R`:

| Metric | Formula | Notes |
|--------|---------|-------|
| `recall@k` | `|hits_k| / |R|` | `|R| ≥ 1` so denominator never 0 |
| `precision@k` | `|hits_k| / k` | denominator is **k**, not len(retrieved) (ASSUMPTION, standard — matches pytrec_eval/ranx) |
| `MRR` | `1 / rank₁` | `rank₁` = position (1-based) of first relevant chunk in deduped `retrieved`; `0` if none |
| `nDCG@k` | `DCG@k / IDCG@k` | binary gains; `0` if `DCG=0` |
| `hit@k` | `1 if |hits_k| > 0 else 0` | |

- `DCG@k = Σ_{i=1..k} relᵢ / log₂(i + 1)`, where `relᵢ ∈ {0,1}` for the chunk at
  rank `i` of `retrieved_k`.
- `IDCG@k = Σ_{i=1..min(|R|, k)} 1 / log₂(i + 1)` (ideal: all relevant ranked first).
- `missed_chunk_ids` = `sorted(R − retrieved_k)` (relevant chunks not in top-k).

## Edge-case behavior (pinned)
- **No retrieved (empty list):** recall=precision=mrr=ndcg=hit=0; `missed = sorted(R)`.
- **k larger than retrieved:** scored on available items only.
- **Query in gold, missing from runs:** scored as a zero-retrieval query (all
  metrics 0) **and** a warning is emitted. Missing retriever output must not
  silently inflate scores — this is the honest CI-gate behavior. (ASSUMPTION.)
- **Query in runs, missing from gold:** excluded from metrics (no ground truth) +
  warning.
- **Empty relevant set:** impossible — `GoldItem.relevant_chunk_ids` requires
  `min_length=1`.

## Worked example A (used as the canonical fixture)
```
R          = {c12, c88}              (|R| = 2)
retrieved  = [c88, c03, c12, c50, c19]   k = 5
```
- `retrieved_5 = [c88, c03, c12, c50, c19]` (no dupes)
- `hits_5 = {c12, c88}` → `|hits_5| = 2`
- **recall@5** = 2 / 2 = **1.0**
- **precision@5** = 2 / 5 = **0.4**
- **MRR**: first relevant is `c88` at rank 1 → 1 / 1 = **1.0**
- **hit@5** = **1**
- **DCG@5**: rel = [1,0,1,0,0] → 1/log₂2 + 1/log₂4 = 1.0 + 0.5 = **1.5**
- **IDCG@5**: min(|R|,k)=2 → 1/log₂2 + 1/log₂3 = 1.0 + 0.6309297535714574 = **1.6309297535714574**
- **nDCG@5** = 1.5 / 1.6309297535714574 = **0.9197207891481876**
- **missed** = `[]`

## Worked example B (a total miss, fewer than k retrieved)
```
R          = {c5}            (|R| = 1)
retrieved  = [c1, c2, c3]    k = 5
```
- recall@5 = 0/1 = **0.0** · precision@5 = 0/5 = **0.0** · MRR = **0.0**
- nDCG@5 = **0.0** · hit@5 = **0** · missed = **["c5"]**

## Aggregate (mean over A and B)
- recall = (1.0 + 0.0)/2 = **0.5**
- precision = (0.4 + 0.0)/2 = **0.2**
- mrr = (1.0 + 0.0)/2 = **0.5**
- ndcg = (0.9197207891481876 + 0.0)/2 = **0.4598603945740938**
- hit = (1 + 0)/2 = **0.5**
