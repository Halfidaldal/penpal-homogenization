"""QZhou embeddings (content). GPU; transformers 4.51.1 (see src/homog/embed.py).

Embeds the full text of every natural and 12 Oct simulated story (RQ1-2: Vendi, MMD), every window (RQ1 position
windows; RQ3-RQ4 grid cells, AI baseline and originals), every contribution (RQ4 turn level) and every human opening
(RQ4 content memory: is a model turn closer to its own opening than to other sources' openings).
Reads data/interim/units (scripts/01_build_units.py).
Writes data/processed/embeddings/qzhou_{story,window,contrib,opening}.parquet.
Usage: python scripts/02_qzhou_embeddings.py
"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, embed  # noqa: E402

I, E = U.INTERIM / "units", U.PROCESSED / "embeddings"
parts = [("story", pd.read_parquet(I / "story_texts.parquet", columns=["story_id", "text"]), ["story_id"], "text"),
         ("window", pd.read_parquet(I / "windows.parquet", columns=["window_id", "text"]), ["window_id"], "text"),
         ("contrib", pd.read_parquet(I / "contributions.parquet", columns=["story_id", "contribution", "text"]),
          ["story_id", "contribution"], "text"),
         ("opening", pd.read_parquet(I / "openings.parquet", columns=["opening_id", "opening"]), ["opening_id"], "opening")]
X = embed.encode_unique(pd.concat([d[c] for _, d, _, c in parts]).tolist(), embed.encode_qzhou)   # one model load
a = 0
for name, d, keys, _ in parts:
    embed.save_wide(d[keys], X[a:a + len(d)], E / f"qzhou_{name}.parquet"); a += len(d)
