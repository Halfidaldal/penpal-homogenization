"""Gemma-4-31B base: cross-story predictability on content words and on masked text. GPU (bfloat16, ~62 GB).

  RQ1-2  whole stories, within each pool (HH, HA, AA-same, AA-cross, AAx-self, AAx-cross, sim-solo, sim-control);
         every story is its own source. Pair gain, and gain per contribution (where in the story).
  RQ3    windows, within each (pool, kind) of the w1 and late windows; contexts never from the target's own source.
See src/homog/cross_story.py for the measures.
Reads data/interim/units (scripts/01_build_units.py). Writes
  data/processed/xstory_pairs_natural.parquet, xstory_contrib_natural.parquet, xstory_pairs_transplant.parquet
  data/interim/gemma_cross_story/tokens_{natural,transplant}_{targets,pairs}.parquet   per-token bits
Usage: python scripts/04_gemma_cross_story.py [--model google/gemma-4-31B] [--batch 8]
"""
import argparse, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, cross_story  # noqa: E402
from homog.lm import LMScorer  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--model", default="google/gemma-4-31B"); ap.add_argument("--batch", type=int, default=8)
a = ap.parse_args()
I, TOK = U.INTERIM / "units", U.INTERIM / "gemma_cross_story"; TOK.mkdir(parents=True, exist_ok=True)
sc = LMScorer(a.model, batch=a.batch)

# RQ1-2: whole stories
S = pd.read_parquet(U.PROCESSED / "stories.parquet")
T = pd.read_parquet(I / "story_texts.parquet").set_index("story_id")
P = {p: [s for s in ids if s in T.index] for p, ids in U.pools(S).items()}
names = list(P)
groups = [((lambda x, p=p: f"{p}|full|{x}"), ids) for p, ids in P.items()]
meta = lambda x, y, gi: dict(pool=names[gi], story_id=x, ctx_story=y, target=f"{names[gi]}|{x}", context=f"{names[gi]}|{y}",
                             source_target=f"{names[gi]}|{x}", source_context=f"{names[gi]}|{y}")
pairs, contrib, tt, tp = cross_story.run(sc, T, groups, {s: s for s in T.index}, meta, by_contribution=True)
pairs.to_parquet(U.PROCESSED / "xstory_pairs_natural.parquet", index=False)
contrib.to_parquet(U.PROCESSED / "xstory_contrib_natural.parquet", index=False)
tt.to_parquet(TOK / "tokens_natural_targets.parquet", index=False); tp.to_parquet(TOK / "tokens_natural_pairs.parquet", index=False)
print(pairs.groupby(["measure", "pool"]).gain.mean().unstack(0).round(4).to_string(), flush=True)

# RQ3: windows
W = pd.read_parquet(I / "windows.parquet"); W = W[W.wtype != "pos"].set_index("window_id")
groups, gk = [], []
for (pool, kind), g in W.groupby(["pool", "kind"]):
    groups.append(((lambda x, pool=pool, kind=kind: f"{pool}|{kind}|{W.story_id[x]}"), g.index.tolist())); gk.append((pool, kind))
meta = lambda x, y, gi: dict(wtype=W.wtype[x], pool=W.pool[x], kind=W.kind[x], arm=W.arm[x], k=W.k[x], h=W.h[x], window_id=x,
                             story_id=W.story_id[x], ctx_story=W.story_id[y], target=f"{W.pool[x]}|{W.story_id[x]}",
                             context=f"{W.pool[x]}|{W.story_id[y]}", source_target=W.src[x], source_context=W.src[y])
pairs, _, tt, tp = cross_story.run(sc, W, groups, W.src.to_dict(), meta)
pairs.to_parquet(U.PROCESSED / "xstory_pairs_transplant.parquet", index=False)
tt.to_parquet(TOK / "tokens_transplant_targets.parquet", index=False); tp.to_parquet(TOK / "tokens_transplant_pairs.parquet", index=False)
print(f"done; contexts truncated: {sc.truncated}")
