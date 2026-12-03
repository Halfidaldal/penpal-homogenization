"""CISR style embeddings (texture: the writer's voice). GPU.

150-word chunk-and-pool (src/homog/embed.py) of the full text of every natural and 12 Oct simulated story (RQ1-2:
Vendi, MMD), every RQ3 window (w1, late) and every human opening (RQ3: whose voice the continuation is written in).
Reads data/interim/units (scripts/01_build_units.py). Writes data/processed/embeddings/cisr_{story,window,opening}.parquet.
Usage: python scripts/03_cisr_embeddings.py
"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, embed  # noqa: E402

I, E = U.INTERIM / "units", U.PROCESSED / "embeddings"
T = pd.read_parquet(I / "story_texts.parquet", columns=["story_id", "text"])
W = pd.read_parquet(I / "windows.parquet", columns=["window_id", "wtype", "text"]); W = W[W.wtype != "pos"]
O = pd.read_parquet(I / "openings.parquet", columns=["opening_id", "opening"])
X = embed.encode_unique(pd.concat([T.text, W.text, O.opening]).tolist(), embed.encode_chunked)
a, b = len(T), len(T) + len(W)
embed.save_wide(T[["story_id"]], X[:a], E / "cisr_story.parquet")
embed.save_wide(W[["window_id"]], X[a:b], E / "cisr_window.parquet")
embed.save_wide(O[["opening_id"]], X[b:], E / "cisr_opening.parquet")
