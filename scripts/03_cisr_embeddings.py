"""CISR style embeddings (the writer's voice; supplementary analysis). GPU.

150-word chunk-and-pool (src/homog/embed.py) of the glyph-normalised text (Brain: 2026-11-24 CISR typography check)
of every natural and 12 Oct simulated story (RQ1-2), every grid window (RQ3-RQ4) and every human opening (whose
voice the continuation is written in).
Reads data/interim/units (scripts/01_build_units.py).
Writes data/processed/embeddings/cisr_{story,window,opening}.parquet.
Usage: python scripts/03_cisr_embeddings.py
"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, embed  # noqa: E402

I, E = U.INTERIM / "units", U.PROCESSED / "embeddings"
W = pd.read_parquet(I / "windows.parquet", columns=["window_id", "wtype", "text"]); W = W[W.wtype == "grid"]
parts = [("story", pd.read_parquet(I / "story_texts.parquet", columns=["story_id", "text"]), "story_id", "text"),
         ("window", W, "window_id", "text"),
         ("opening", pd.read_parquet(I / "openings.parquet", columns=["opening_id", "opening"]), "opening_id", "opening")]
X = embed.encode_unique([embed.normalise_glyphs(t) for _, d, _, c in parts for t in d[c]], embed.encode_chunked)
a = 0
for name, d, key, _ in parts:
    embed.save_wide(d[[key]], X[a:a + len(d)], E / f"cisr_{name}.parquet"); a += len(d)
