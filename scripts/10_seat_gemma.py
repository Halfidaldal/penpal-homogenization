"""Gemma-4-31B base: cross-story predictability of the seat units (scripts/08_seat_units.py). GPU.

Every unit (full seats and pairs of turns) is scored alone and after M = 6 units of the same pool from other stories,
any writer (same_writer flags the pairs that share one), plain and masked text: content, plain_fw and texture, as for
whole stories (src/homog/cross_story.py). The seat is scored without its partner's turns, as the transplant windows
are scored without the human opening.
Writes data/processed/xstory_pairs_seat.parquet and data/interim/gemma_cross_story/tokens_seat_{targets,pairs}.parquet.
--mask-pron (robustness check for form): score seats_pron.parquet (scripts/08_seat_units.py --mask-pron), PRON added
to the content words. Same pairs; outputs get the suffix _pron (xstory_pairs_seat_pron.parquet, gemma_cross_story_pron/).
Usage: python scripts/10_seat_gemma.py [--plan-only] [--mask-pron] [--model google/gemma-4-31B]
"""
import argparse, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, cross_story  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="google/gemma-4-31B"); ap.add_argument("--batch", type=int, default=64)
ap.add_argument("--max-tokens", type=int, default=32768, help="padded tokens per batch")
ap.add_argument("--plan-only", action="store_true", help="build the pairs and print their counts; no model")
ap.add_argument("--mask-pron", action="store_true", help="seat units masked with PRON as content; outputs get _pron")
a = ap.parse_args()
X = "_pron" if a.mask_pron else ""
TOK = U.INTERIM / f"gemma_cross_story{X}"; TOK.mkdir(parents=True, exist_ok=True)
D = pd.read_parquet(U.INTERIM / "units" / f"seats{X}.parquet").set_index("unit_id")
groups = [((lambda x, p=p: f"seat|{p}|{D.story_id[x]}"), g.index.tolist()) for p, g in D.groupby("pool")]
plan = cross_story.plan(groups, D.story_id.to_dict())
cols = ["unit", "pool", "cond", "seat", "who", "first_turn", "story_id", "model", "writer"]
meta = lambda x, y, gi: dict(unit_id=x, ctx_unit=y, **{c: D[c][x] for c in cols}, ctx_story=D.story_id[y],
                             ctx_writer=D.writer[y], same_writer=cross_story.shares(D.writer[x], D.writer[y]))
sw = sum(cross_story.shares(D.writer[x], D.writer[y]) for x, y, _ in plan)
print(f"seats: {len(plan)} pairs ({sw} same-writer), {len({p[0] for p in plan})} targets of {len(D)} units", flush=True)
if a.plan_only:
    sys.exit()

from homog.lm import LMScorer  # noqa: E402
sc = LMScorer(a.model, batch=a.batch, max_tokens=a.max_tokens)
pairs, _, tt, tp = cross_story.run(sc, D, plan, meta)
pairs.to_parquet(U.PROCESSED / f"xstory_pairs_seat{X}.parquet", index=False)
tt.to_parquet(TOK / "tokens_seat_targets.parquet", index=False); tp.to_parquet(TOK / "tokens_seat_pairs.parquet", index=False)
f = pairs[pairs.unit == "full"]
print(f.groupby(["measure", "pool"]).gain.mean().unstack(0).round(4).to_string(), flush=True)
print(f"done; contexts truncated: {sc.truncated}")
