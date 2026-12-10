"""Seat units for RQ1 on model output: each writer's half of every natural story (src/homog/seats.py). CPU (spaCy).

Reads data/interim/units/contributions.parquet (scripts/01_build_units.py; run 01 first).
Writes data/interim/units/seats.parquet (text, masked text, content and tag spans) and
data/processed/seats.parquet (the same without text).
--mask-pron (robustness check for form): read seats.parquet as built above, remask it with PRON added to the content
words (masking.CONTENT_PRON) and write seats_pron.parquet next to it; only script 10 --mask-pron reads it.
Usage: python scripts/08_seat_units.py [--pair-turns 2] [--mask-pron]
"""
import argparse, json, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from homog import units as U, masking, seats  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--pair-turns", type=int, default=2)
ap.add_argument("--mask-pron", action="store_true", help="remask the built seats with PRON as content (seats_pron)")
a = ap.parse_args()
I = U.INTERIM / "units"
if a.mask_pron:
    D = pd.read_parquet(I / "seats.parquet")
    u = D.text.drop_duplicates().tolist(); M = dict(zip(u, masking.mask(u, content_pos=masking.CONTENT_PRON)))
    D["masked"] = [M[t]["masked"] for t in D.text]
    D["content_spans"] = [json.dumps(M[t]["content_spans"]) for t in D.text]
    D["tag_spans"] = [json.dumps(M[t]["tag_spans"]) for t in D.text]
    D.to_parquet(I / "seats_pron.parquet", index=False)
    n = D.masked.str.count(r"\bPRON\b").sum() / D.tag_spans.map(lambda x: len(json.loads(x))).sum()
    print(f"pron masking: {len(D)} seat units; PRON = {n:.1%} of tags", flush=True)
    sys.exit()
D = seats.seat_units(pd.read_parquet(I / "contributions.parquet"), a.pair_turns)
u = D.text.drop_duplicates().tolist(); M = dict(zip(u, masking.mask(u)))
D["masked"] = [M[t]["masked"] for t in D.text]
D["content_spans"] = [json.dumps(M[t]["content_spans"]) for t in D.text]
D["tag_spans"] = [json.dumps(M[t]["tag_spans"]) for t in D.text]
D.to_parquet(I / "seats.parquet", index=False)
D.drop(columns=["text", "masked", "content_spans", "tag_spans"]).to_parquet(U.PROCESSED / "seats.parquet", index=False)
f = D[D.unit == "full"]
print(f.groupby("pool").agg(seats=("story_id", "size"), turns=("n_turns", "median"),
                            words=("text", lambda t: t.str.split().str.len().median())).to_string(), flush=True)
print(f"units: {len(D)} ({len(f)} full seats, {(D.unit == 'pos').sum()} pairs of turns)")
