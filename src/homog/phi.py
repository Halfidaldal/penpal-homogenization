"""Share of a text's information that the human input accounts for (Xie et al. 2026; VM lang/v4/gpu_v4.py phi and
gpu_v4_mis.py phi_mis): phi = [s(y | BOS) - s(y | x)] / s(y | BOS).
  windows  every transplant and original window (w1, late; j > 0), x = its own human opening; control: x = the
           opening of a different source in the same arm at the same j (seeded crc32(pool|kind|story_id)) -> phi_mis
  turns    every model turn of a transplant story, x = the human contributions up to the cut j, joined with "\n\n"
"""
import zlib
import numpy as np, pandas as pd
from .units import cut_j


def windows(sc, W, O):
    """W: windows (window_id, wtype, pool, kind, arm, story_id, j, src, text); O: openings (arm, src, j, opening)."""
    own = {(a, s, j): o for a, s, j, o in zip(O.arm, O.src, O.j, O.opening)}
    a = W[W.kind.isin(["transplant", "original"]) & (W.j > 0)].copy()
    a["x"] = [own.get((ar, s, j)) for ar, s, j in zip(a.arm, a.src, a.j)]
    a = a[a.x.notna()]
    mis = []
    for r in a.itertuples():
        cand = O[(O.arm == r.arm) & (O.j == r.j) & (O.src != r.src)].opening.tolist()
        mis.append(cand[np.random.default_rng(zlib.crc32(f"{r.pool}|{r.kind}|{r.story_id}".encode())).integers(len(cand))] if cand else None)
    a["x_mis"] = mis
    ids = lambda t: sc.tok(t, add_special_tokens=False)["input_ids"]
    jobs = {("bos", t): ([sc.bos], ids(t)) for t in a.text}
    jobs.update({("x", t, o): ([sc.bos] + ids(o) + sc.sep, ids(t)) for t, o in zip(a.text, a.x)})
    jobs.update({("x", t, o): ([sc.bos] + ids(o) + sc.sep, ids(t)) for t, o in zip(a.text, a.x_mis) if o})
    keys = list(jobs); print(f"phi windows: {len(a)} windows, {len(keys)} sequences", flush=True)
    bits = {k: float(b.mean()) for k, b in zip(keys, sc.target_bits([jobs[k] for k in keys]))}
    a["s_bos"] = [bits[("bos", t)] for t in a.text]
    a["s_x"] = [bits[("x", t, o)] for t, o in zip(a.text, a.x)]
    a["s_mis"] = [bits[("x", t, o)] if o else np.nan for t, o in zip(a.text, a.x_mis)]
    a["phi"], a["phi_mis"] = (a.s_bos - a.s_x) / a.s_bos, (a.s_bos - a.s_mis) / a.s_bos
    return a.drop(columns=["text", "masked", "content_spans", "tag_spans", "x", "x_mis"], errors="ignore")


def turns(sc, C, S):
    """C: contributions; S: stories. Every model turn after the cut of the gt-hh, gt-ha and gt-ah stories."""
    ids = lambda t: sc.tok(t, add_special_tokens=False)["input_ids"]
    G = C[C.cond.isin(["gt-hh", "gt-ha", "gt-ah"])].merge(S[["story_id", "k"]].rename(columns={"k": "k_"}), on="story_id")
    G["j"] = [int(cut_j(a, k)) for a, k in zip(G.arm, G.k_)]
    rows, jobs = [], {}
    for sid, g in G.groupby("story_id", sort=False):
        j = int(g.j.iat[0]); xi = []
        for t in g[(g.origin == "human") & (g.contribution <= j)].text:
            xi += ids(t) + sc.sep
        for r in g[g.contribution > j].itertuples():
            ti = ids(r.text)
            if ti:
                jobs[("bos", sid, r.contribution)] = ([sc.bos], ti); jobs[("x", sid, r.contribution)] = ([sc.bos] + xi, ti)
                rows.append(dict(story_id=sid, contribution=int(r.contribution), cond=r.cond, k=int(r.k_), j=j,
                                 lag=int(r.contribution - j), origin=r.origin))
    keys = list(jobs); print(f"phi turns: {len(rows)} turns, {len(keys)} sequences", flush=True)
    bits = {k: float(b.mean()) for k, b in zip(keys, sc.target_bits([jobs[k] for k in keys]))}
    T = pd.DataFrame(rows)
    T["s_bos"] = [bits[("bos", s, c)] for s, c in zip(T.story_id, T.contribution)]
    T["s_x"] = [bits[("x", s, c)] for s, c in zip(T.story_id, T.contribution)]
    T["phi"] = (T.s_bos - T.s_x) / T.s_bos
    return T
