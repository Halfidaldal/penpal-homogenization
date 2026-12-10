"""Seats: one writer's half of a natural story, so that RQ1 can compare model output across conditions.

A story has two seats: the opener (who wrote contribution 1) and the responder. Seats are taken over contributions
1-16, which every natural story has (AH 17, HA 16-18, HH 20, AA 19-20), so each seat covers the same positions in
every condition: the opener 1, 3, ..., 15 and the responder 2, 4, ..., 16 (eight turns).
  HA    human = opener, model = responder (by origin: a few stories do not alternate strictly)
  AH    model = opener, human = responder (by origin)
  HH, AA-same, AA-cross   by parity (AA-cross cross pairs: parity agrees with each seat's model)
pool = COND|model or COND|human for HA and AH, COND|opener or COND|responder otherwise. Comparisons:
  model as responder  HA|model  against AA-same|responder; HH|responder as the human reference
  model as opener     AH|model  against AA-same|opener;    HH|opener
  humans              HA|human  against HH|opener;          AH|human against HH|responder
Units:
  full  the seat's turns 1-16 joined by " " (as windows are)
  pos   two consecutive seat turns, sliding (seat turns w, w + 1; w = 1 .. 7), pool pos|WW|<pool>; w = 1, 3, 5, 7 are
        the seat's half of the RQ1 test windows 1-4, 5-8, 9-12 and 13-16
writer: HH seat human:<story>:<seat>; HA and AH human seat human:<story>; a model seat its model.
What a seat takes over from its partner counts as part of its output (as the transplant counts what the model takes
from the human opening), so seats are measured on their own text only.
"""
import json
import numpy as np, pandas as pd

LAST = 16
CONDS = ["HH", "HA", "AH", "AA-same", "AA-cross"]


def seat_of(C):
    """Contributions 1-16 of the natural stories with seat (opener, responder) and who (human, model)."""
    d = C[C.cond.isin(CONDS) & (C.contribution <= LAST)].copy()
    opener_origin = np.where(d.cond == "HA", "human", "ai")
    d["seat"] = np.where(d.cond.isin(["HA", "AH"]), np.where(d.origin == opener_origin, "opener", "responder"),
                         np.where(d.contribution % 2 == 1, "opener", "responder"))
    d["who"] = np.where(d.origin == "human", "human", "model")
    return d.sort_values(["story_id", "contribution"])


def seat_units(C, pair_turns=2):
    """One row per unit (full seat, and sliding pairs of seat turns), with text."""
    d = seat_of(C)
    rows = []
    for (s, seat), g in d.groupby(["story_id", "seat"], sort=False):
        cond, who = g.cond.iat[0], g.who.iat[0]
        assert g.who.nunique() == 1, (s, seat)
        m = g.contrib_model.dropna()
        model = m.mode().iat[0] if len(m) else None
        writer = (f"human:{s}" + (f":{seat}" if cond == "HH" else "")) if who == "human" else model
        pool = f"{cond}|{who if cond in ('HA', 'AH') else seat}"
        base = dict(cond=cond, seat=seat, who=who, story_id=s, model=model, writer=writer, pairing=g.pairing.iat[0])
        t, c = g.text.tolist(), g.contribution.tolist()
        rows.append(dict(unit="full", pool=pool, first_turn=1, n_turns=len(t), contributions=c, text=" ".join(t), **base))
        for i in range(len(t) - pair_turns + 1):
            rows.append(dict(unit="pos", pool=f"pos|{i + 1:02d}|{pool}", first_turn=i + 1, n_turns=pair_turns,
                             contributions=c[i:i + pair_turns], text=" ".join(t[i:i + pair_turns]), **base))
    U = pd.DataFrame(rows)
    U.insert(0, "unit_id", U.unit + "|" + U.pool + "|" + U.story_id)
    U["contributions"] = U.contributions.map(json.dumps)
    return U

