"""Gemma-4-31B base: cross-story predictability on content words and on masked text. GPU (bfloat16, ~62 GB).

  natural   RQ1-2 whole stories, within each pool (HH, HA, AH, HA+AH, AA-same, AA-cross, AAx-self, AAx-cross,
            sim-solo, sim-control); every story is its own source. Pair gain, and gain per contribution.
  grid      RQ3-RQ4 grid windows, within each (pool, kind): every transplant cell, and per position the AI baseline
            and the originals.
  validity  HHT transplant cells at lag 1: one sibling context (same opening, other model) and one same-writer
            context (same model, other opening) per target; the baseline is the grid pairs of the same cells.
Contexts come from another source and any writer; plain and masked text are scored on the same pairs, and
same_writer marks the pairs that share a writer.
See src/homog/cross_story.py for the measures.
Reads data/interim/units (scripts/01_build_units.py). Writes, per part,
  data/processed/xstory_pairs_natural.parquet, xstory_contrib_natural.parquet   (natural)
  data/processed/xstory_pairs_grid.parquet                                       (grid)
  data/processed/xstory_pairs_validity.parquet                                   (validity)
  data/interim/gemma_cross_story/tokens_<part>_{targets,pairs}.parquet           per-token bits
--mask-pron (robustness check): score the units masked with PRON as content (scripts/01_build_units.py --mask-pron).
The pairs are the same; content and texture change, plain text does not. Every output above gets the suffix _pron
(xstory_pairs_grid_pron.parquet, gemma_cross_story_pron/), so the main results stay as they are.
Usage: python scripts/04_gemma_cross_story.py [--part natural grid validity] [--model google/gemma-4-31B] [--mask-pron]
"""
import argparse, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, cross_story  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--part", nargs="+", default=["natural", "grid", "validity"], choices=["natural", "grid", "validity"])
ap.add_argument("--model", default="google/gemma-4-31B"); ap.add_argument("--batch", type=int, default=64)
ap.add_argument("--max-tokens", type=int, default=32768, help="padded tokens per batch")
ap.add_argument("--plan-only", action="store_true", help="build the pairs and print their counts; no model")
ap.add_argument("--mask-pron", action="store_true", help="units masked with PRON as content; outputs get _pron")
a = ap.parse_args()
X = "_pron" if a.mask_pron else ""
I, TOK = U.INTERIM / "units", U.INTERIM / f"gemma_cross_story{X}"; TOK.mkdir(parents=True, exist_ok=True)
S = pd.read_parquet(U.PROCESSED / "stories.parquet")
sc = None
if not a.plan_only:
    from homog.lm import LMScorer
    sc = LMScorer(a.model, batch=a.batch, max_tokens=a.max_tokens)


def save(part, res):
    pairs, contrib, tt, tp = res
    pairs.to_parquet(U.PROCESSED / f"xstory_pairs_{part}{X}.parquet", index=False)
    if len(contrib):
        contrib.to_parquet(U.PROCESSED / f"xstory_contrib_{part}{X}.parquet", index=False)
    tt.to_parquet(TOK / f"tokens_{part}_targets.parquet", index=False); tp.to_parquet(TOK / f"tokens_{part}_pairs.parquet", index=False)


def count(p, wr):
    return f"{len(p)} pairs, {sum(cross_story.shares(wr[x], wr[y]) for x, y, _ in p)} same-writer, {len({q[0] for q in p})} targets"


if "natural" in a.part:
    T = pd.read_parquet(I / f"story_texts{X}.parquet").set_index("story_id")
    P = {p: [s for s in ids if s in T.index] for p, ids in U.pools(S).items()}
    names, wr = list(P), U.writer(S)
    groups = [((lambda x, p=p: f"{p}|full|{x}"), ids) for p, ids in P.items()]
    meta = lambda x, y, gi: dict(pool=names[gi], story_id=x, ctx_story=y, writer=wr[x], ctx_writer=wr[y],
                                 same_writer=cross_story.shares(wr[x], wr[y]),
                                 target=f"{names[gi]}|{x}", context=f"{names[gi]}|{y}")
    plan = cross_story.plan(groups, {s: s for s in T.index})
    print("natural:", count(plan, wr), flush=True)
    if sc:
        res = cross_story.run(sc, T, plan, meta, by_contribution=True); save("natural", res)
        print(res[0].groupby(["measure", "pool"]).gain.mean().unstack(0).round(4).to_string(), flush=True)

if {"grid", "validity"} & set(a.part):
    W = pd.read_parquet(I / f"windows{X}.parquet"); W = W[W.wtype == "grid"].set_index("window_id")
    groups = [((lambda x, pool=pool, kind=kind: f"{pool}|{kind}|{W.story_id[x]}"), g.index.tolist())
              for (pool, kind), g in W.groupby(["pool", "kind"])]
    src, wr = W.src.to_dict(), W.writer.to_dict()
    cols = ["pool", "kind", "arm", "k", "l", "p", "h", "story_id", "model", "writer"]
    meta = lambda x, y, gi: dict(window_id=x, ctx_window=y, **{c: W[c][x] for c in cols}, ctx_story=W.story_id[y],
                                 ctx_writer=W.writer[y], same_writer=cross_story.shares(wr[x], wr[y]),
                                 source_target=W.src[x], source_context=W.src[y])
    if "grid" in a.part:
        plan = cross_story.plan(groups, src)
        print("grid:", count(plan, wr), f"of {len(W)} windows", flush=True)
        if sc:
            save("grid", cross_story.run(sc, W, plan, meta))
    if "validity" in a.part:
        v = [g for g in groups if g[1] and W.kind[g[1][0]] == "transplant" and W.arm[g[1][0]] == "HHT" and W.l[g[1][0]] == 1]
        plan = cross_story.plan_validity(v, src, wr)
        print(f"validity: {pd.Series([p[3] for p in plan]).value_counts().to_dict()}", flush=True)
        if sc:
            vmeta = lambda x, y, gi: dict(**meta(x, y, gi), relation="sibling" if W.src[x] == W.src[y] else "same_writer")
            save("validity", cross_story.run(sc, W, plan, vmeta))

if sc:
    print(f"done; contexts truncated: {sc.truncated}")
