"""Gemma-4-31B base: novelty (and transience, resonance inputs) of every contribution of every story. GPU.

See src/homog/novelty.py. Reads data/interim/units/contributions.parquet (scripts/01_build_units.py).
Writes data/processed/novelty_turns.parquet.
Usage: python scripts/05_gemma_novelty.py [--model google/gemma-4-31B] [--batch 64] [--max-tokens 32768]
"""
import argparse, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, novelty  # noqa: E402
from homog.lm import LMScorer  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--model", default="google/gemma-4-31B"); ap.add_argument("--batch", type=int, default=64)
ap.add_argument("--max-tokens", type=int, default=32768)
a = ap.parse_args()
C = pd.read_parquet(U.INTERIM / "units" / "contributions.parquet")
sc = LMScorer(a.model, batch=a.batch, max_tokens=a.max_tokens)
novelty.score(sc, C).to_parquet(U.PROCESSED / "novelty_turns.parquet", index=False)
print(f"done; contexts truncated: {sc.truncated}")
