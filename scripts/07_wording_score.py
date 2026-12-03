"""Post-trained wording score of every contribution (Gemma-4-12B base against -it). GPU.

See src/homog/wording.py. Reads data/interim/units/contributions.parquet (scripts/01_build_units.py).
Writes data/processed/wording_turns.parquet.
Usage: python scripts/07_wording_score.py [--base google/gemma-4-12B] [--tuned google/gemma-4-12B-it] [--batch 32]
"""
import argparse, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, wording  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="google/gemma-4-12B"); ap.add_argument("--tuned", default="google/gemma-4-12B-it")
ap.add_argument("--batch", type=int, default=32)
a = ap.parse_args()
C = pd.read_parquet(U.INTERIM / "units" / "contributions.parquet")
wording.score(C, a.base, a.tuned, a.batch).to_parquet(U.PROCESSED / "wording_turns.parquet", index=False)
