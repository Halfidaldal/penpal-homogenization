"""Embeddings of the seat units (scripts/08_seat_units.py). GPU.

  --model qzhou  QZhou on the seat texts (content). Run in the embed environment (transformers 4.51.1).
  --model cisr   CISR on the glyph-normalised seat texts, 150-word chunk-and-pool (supplementary).
Writes data/processed/embeddings/{qzhou,cisr}_seat.parquet, keyed by unit_id (full seats and pairs of turns).
Usage: python scripts/09_seat_embeddings.py --model qzhou|cisr
"""
import argparse, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, embed  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True, choices=["qzhou", "cisr"])
a = ap.parse_args()
D = pd.read_parquet(U.INTERIM / "units" / "seats.parquet", columns=["unit_id", "text"])
if a.model == "qzhou":
    X = embed.encode_unique(D.text.tolist(), embed.encode_qzhou)
else:
    X = embed.encode_unique([embed.normalise_glyphs(t) for t in D.text], embed.encode_chunked)
embed.save_wide(D[["unit_id"]], X, U.PROCESSED / "embeddings" / f"{a.model}_seat.parquet")
