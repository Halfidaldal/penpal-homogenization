"""QZhou embeddings (content). GPU; transformers 4.51.1 (see src/homog/embed.py).

Embeds the full text of every natural and 12 Oct simulated story (RQ1-2: Vendi, MMD), every window (RQ1 position
windows, RQ3 w1 and late windows) and every contribution (RQ4).
Reads data/interim/units (scripts/01_build_units.py). Writes data/processed/embeddings/qzhou_{story,window,contrib}.parquet.
Usage: python scripts/02_qzhou_embeddings.py
"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, embed  # noqa: E402

I, E = U.INTERIM / "units", U.PROCESSED / "embeddings"
T = pd.read_parquet(I / "story_texts.parquet", columns=["story_id", "text"])
W = pd.read_parquet(I / "windows.parquet", columns=["window_id", "text"])
C = pd.read_parquet(I / "contributions.parquet", columns=["story_id", "contribution", "text"])
texts = pd.concat([T.text, W.text, C.text]).tolist()
X = embed.encode_unique(texts, embed.encode_qzhou)                       # one model load for all three
a, b = len(T), len(T) + len(W)
embed.save_wide(T[["story_id"]], X[:a], E / "qzhou_story.parquet")
embed.save_wide(W[["window_id"]], X[a:b], E / "qzhou_window.parquet")
embed.save_wide(C[["story_id", "contribution"]], X[b:], E / "qzhou_contrib.parquet")
