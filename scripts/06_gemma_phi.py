"""Gemma-4-31B base: phi, the share of a text's information the human opening accounts for, with a control opening
from another source (RQ3 grid windows, RQ4 model turns by lag). GPU.

See src/homog/phi.py. Reads data/interim/units (scripts/01_build_units.py).
Writes data/processed/phi_windows.parquet and phi_turns.parquet.
Usage: python scripts/06_gemma_phi.py [--model google/gemma-4-31B] [--batch 64] [--max-tokens 32768]
"""
import argparse, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, phi  # noqa: E402
from homog.lm import LMScorer  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--model", default="google/gemma-4-31B")
ap.add_argument("--batch", type=int, default=64); ap.add_argument("--max-tokens", type=int, default=32768)
a = ap.parse_args()
I = U.INTERIM / "units"
W = pd.read_parquet(I / "windows.parquet"); W = W[W.wtype == "grid"]
O = pd.read_parquet(I / "openings.parquet")
sc = LMScorer(a.model, batch=a.batch, max_tokens=a.max_tokens)
phi.windows(sc, W, O).to_parquet(U.PROCESSED / "phi_windows.parquet", index=False)
phi.turns(sc, pd.read_parquet(I / "contributions.parquet"), pd.read_parquet(U.PROCESSED / "stories.parquet"), O
          ).to_parquet(U.PROCESSED / "phi_turns.parquet", index=False)
print(f"done; contexts truncated: {sc.truncated}")
