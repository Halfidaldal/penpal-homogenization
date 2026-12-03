"""Gemma-4-31B base: phi, the share of a text's information the human opening accounts for (RQ3 windows, RQ4 turns). GPU.

See src/homog/phi.py. Reads data/interim/units (scripts/01_build_units.py).
Writes data/processed/phi_windows.parquet and phi_turns.parquet.
Usage: python scripts/06_gemma_phi.py [--model google/gemma-4-31B] [--batch 8]
"""
import argparse, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, phi  # noqa: E402
from homog.lm import LMScorer  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--model", default="google/gemma-4-31B"); ap.add_argument("--batch", type=int, default=8)
a = ap.parse_args()
I = U.INTERIM / "units"
W = pd.read_parquet(I / "windows.parquet"); W = W[W.wtype != "pos"]
sc = LMScorer(a.model, batch=a.batch)
phi.windows(sc, W, pd.read_parquet(I / "openings.parquet")).to_parquet(U.PROCESSED / "phi_windows.parquet", index=False)
phi.turns(sc, pd.read_parquet(I / "contributions.parquet"), pd.read_parquet(U.PROCESSED / "stories.parquet")
          ).to_parquet(U.PROCESSED / "phi_turns.parquet", index=False)
print(f"done; contexts truncated: {sc.truncated}")
