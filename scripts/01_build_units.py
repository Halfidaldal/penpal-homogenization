"""Build the text units every metric is computed on. CPU only (spaCy).

Reads the cleaned stories (data/<condition>/interim) and the simulations (data/raw/simulations); see src/homog/units.py.
Writes
  data/interim/units/contributions.parquet  one row per contribution (text, origin, model)
  data/interim/units/story_texts.parquet    full text of every natural and 12 Oct simulated story (RQ1, RQ2): the
                                            contributions joined by " ", their character spans, masked text, spans
  data/interim/units/windows.parquet        five-contribution windows with text and masked text:
                                            pos (RQ1, contributions 1-5, 6-10, 11-15, 16-20 of every natural story),
                                            w1 and late (RQ3, transplant / original / AI baseline)
  data/interim/units/openings.parquet       human openings of the transplant (RQ3 voice and phi)
  data/processed/{stories,windows,openings}.parquet   the same without text
Usage: python scripts/01_build_units.py
"""
import json, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, masking  # noqa: E402

OUT = U.INTERIM / "units"; OUT.mkdir(parents=True, exist_ok=True); U.PROCESSED.mkdir(parents=True, exist_ok=True)
C = U.contributions(); S = U.stories(C)
C.to_parquet(OUT / "contributions.parquet", index=False); S.to_parquet(U.PROCESSED / "stories.parquet", index=False)
print(S.groupby("cond").size().to_string(), flush=True)

# full stories of the RQ1-2 pools, with contribution spans (contiguous: each runs to the next one's start)
keep = sorted({s for ids in U.pools(S).values() for s in ids})
rows = []
for s, g in C[C.story_id.isin(keep)].groupby("story_id", sort=False):
    starts, pos = [], 0
    for t in g.text:
        starts.append(pos); pos += len(t) + 1
    text = " ".join(g.text)
    bounds = [(a, b) for a, b in zip(starts, starts[1:] + [len(text)])]
    rows.append(dict(story_id=s, text=text, contributions=g.contribution.tolist(), bounds=bounds))
T = pd.DataFrame(rows)
M = masking.mask(T.text.tolist(), T.bounds.tolist())
T["masked"] = [m["masked"] for m in M]
for c in ["content_spans", "tag_spans", "masked_bounds"]:
    T[c] = [json.dumps(m[c]) for m in M]
T["bounds"] = T.bounds.map(json.dumps)
T.to_parquet(OUT / "story_texts.parquet", index=False)
print(f"story texts: {len(T)}", flush=True)

W = pd.DataFrame(U.position_windows(C, S) + U.transplant_windows(C, S))
W.insert(0, "window_id", W.wtype + "|" + W.pool + "|" + W.kind + "|" + W.story_id)
u = W.text.drop_duplicates().tolist(); M = dict(zip(u, masking.mask(u)))
W["masked"] = [M[t]["masked"] for t in W.text]
W["content_spans"] = [json.dumps(M[t]["content_spans"]) for t in W.text]
W["tag_spans"] = [json.dumps(M[t]["tag_spans"]) for t in W.text]
W.to_parquet(OUT / "windows.parquet", index=False)
W.drop(columns=["text", "masked", "content_spans", "tag_spans"]).to_parquet(U.PROCESSED / "windows.parquet", index=False)
print(W.groupby(["wtype", "kind"]).size().to_string(), flush=True)

O = U.openings(C, W[W.wtype != "pos"])
O.to_parquet(OUT / "openings.parquet", index=False)
O.drop(columns="opening").to_parquet(U.PROCESSED / "openings.parquet", index=False)
print(f"openings: {len(O)}")
