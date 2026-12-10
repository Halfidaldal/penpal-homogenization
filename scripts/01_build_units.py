"""Build the text units every metric is computed on. CPU only (spaCy).

Reads the cleaned stories (data/<condition>/interim) and the simulations (data/raw/simulations); see src/homog/units.py.
Writes
  data/interim/units/contributions.parquet  one row per contribution (text, origin, model)
  data/interim/units/story_texts.parquet    full text of every natural and 12 Oct simulated story (RQ1, RQ2): the
                                            contributions joined by " ", their character spans, masked text, spans
  data/interim/units/windows.parquet        windows with text and masked text:
                                            pos (RQ1, sliding four-contribution windows over every natural story),
                                            grid (RQ3-RQ4, cut x lag: transplant cells, and per position the AI
                                            baseline and the originals; see units.grid_windows)
  data/interim/units/openings.parquet       human openings of the transplant, every source at every grid cut
                                            (RQ3 voice, RQ4 content memory, phi)
  data/processed/{stories,windows,openings}.parquet   the same without text
--mask-pron (robustness check): read story_texts and windows as built above, remask them with PRON added to the
content words (masking.CONTENT_PRON), and write story_texts_pron.parquet and windows_pron.parquet next to them.
Nothing else is rebuilt or overwritten; only script 04 reads the masked text.
Usage: python scripts/01_build_units.py [--mask-pron]
"""
import argparse, json, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, masking  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--mask-pron", action="store_true", help="remask the built units with PRON as content (writes *_pron)")
a = ap.parse_args()
OUT = U.INTERIM / "units"; OUT.mkdir(parents=True, exist_ok=True); U.PROCESSED.mkdir(parents=True, exist_ok=True)


def mask_stories(T, bounds, content_pos=masking.CONTENT):
    M = masking.mask(T.text.tolist(), bounds, content_pos=content_pos)
    T["masked"] = [m["masked"] for m in M]
    for c in ["content_spans", "tag_spans", "masked_bounds"]:
        T[c] = [json.dumps(m[c]) for m in M]


def mask_windows(W, content_pos=masking.CONTENT):
    u = W.text.drop_duplicates().tolist(); M = dict(zip(u, masking.mask(u, content_pos=content_pos)))
    W["masked"] = [M[t]["masked"] for t in W.text]
    W["content_spans"] = [json.dumps(M[t]["content_spans"]) for t in W.text]
    W["tag_spans"] = [json.dumps(M[t]["tag_spans"]) for t in W.text]
    return len(u)


if a.mask_pron:
    T = pd.read_parquet(OUT / "story_texts.parquet")
    mask_stories(T, [json.loads(b) for b in T.bounds], masking.CONTENT_PRON)
    T.to_parquet(OUT / "story_texts_pron.parquet", index=False)
    W = pd.read_parquet(OUT / "windows.parquet")
    mask_windows(W, masking.CONTENT_PRON)
    W.to_parquet(OUT / "windows_pron.parquet", index=False)
    tags = lambda D: D.masked.str.count(r"\bPRON\b").sum() / D.tag_spans.map(lambda x: len(json.loads(x))).sum()
    print(f"pron masking: {len(T)} story texts, {len(W)} windows; PRON = {tags(T):.1%} of story tags, "
          f"{tags(W):.1%} of window tags", flush=True)
    sys.exit()

C = U.contributions(); S = U.stories(C)
C.to_parquet(OUT / "contributions.parquet", index=False); S.to_parquet(U.PROCESSED / "stories.parquet", index=False)
print(S.groupby("cond").size().to_string(), flush=True)
old = C[(C.contrib_model == "gpt-4.1") & ~C.cond.str.startswith("sim-")].groupby("cond").story_id.nunique()
if len(old):                                        # the 12 Oct sim pools are left out of the analysis for now
    print(f"WARNING gpt-4.1 stories still in the data: {old.to_dict()} (AA-cross swap not finalized?)", flush=True)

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
mask_stories(T, T.bounds.tolist())
T["bounds"] = T.bounds.map(json.dumps)
T.to_parquet(OUT / "story_texts.parquet", index=False)
print(f"story texts: {len(T)}", flush=True)

W = pd.DataFrame(U.position_windows(C, S) + U.grid_windows(C, S))
W.insert(0, "window_id", W.wtype + "|" + W.pool + "|" + W.kind + "|" + W.story_id)
n_unique = mask_windows(W)
W.to_parquet(OUT / "windows.parquet", index=False)
W.drop(columns=["text", "masked", "content_spans", "tag_spans"]).to_parquet(U.PROCESSED / "windows.parquet", index=False)
print(W.groupby(["wtype", "arm", "kind"], dropna=False).size().to_string(), flush=True)
print(f"windows: {len(W)}, unique texts: {n_unique}", flush=True)

O = U.openings(C, W[W.wtype == "grid"])
O.to_parquet(OUT / "openings.parquet", index=False)
O.drop(columns="opening").to_parquet(U.PROCESSED / "openings.parquet", index=False)
print(f"openings: {len(O)}")
