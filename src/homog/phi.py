"""Share of a text's information that the human input accounts for (Xie et al. 2026; VM lang/grid/grid_prep.py,
22 Nov 2026): phi = [s(y | BOS) - s(y | x)] / s(y | BOS). Every phi has a control: the same text after another
source's human input in the same arm at the same cut (phi_mis), so phi - phi_mis is what this human contributed.
  windows  every grid transplant window, x = its own human opening (the source's human contributions <= j, joined by
           spaces); and, per grid cell, every source's original window at the same position after its own opening
           at that cut. Control seeded crc32(pool|kind|story_id).
  turns    every model turn of a transplant story at a grid cut (j = k), x = its own human turns <= j, each followed
           by "\n\n"; control: another source's human turns at the same (arm, j), one per story, seeded
           crc32(turn|story_id).
"""
import zlib
import numpy as np, pandas as pd

rng = lambda key: np.random.default_rng(zlib.crc32(key.encode()))


def _mis(O, arm, src, j, key):
    cand = O.index[(O.arm == arm) & (O.j == j) & (O.src != src)].tolist()
    return cand[rng(key).integers(len(cand))] if cand else None


def _bits(sc, jobs, what):
    keys = list(jobs); print(f"phi {what}: {len(keys)} sequences", flush=True)
    return {k: float(b.mean()) for k, b in zip(keys, sc.target_bits([jobs[k] for k in keys]))}


def windows(sc, W, O):
    """W: grid windows (window_id, pool, kind, arm, story_id, k, l, p, j, h, src, text); O: openings (arm, src, j,
    opening), one per source of the arm at every grid cut."""
    G = W[W.wtype == "grid"]
    opi = {(a, s, j): i for i, (a, s, j) in enumerate(zip(O.arm, O.src, O.j))}
    ref = {(a, p, s): r for a, p, s, r in zip(G.arm, G.p, G.story_id, G.itertuples()) if r.kind == "original"}
    rows = []
    for r in G[G.kind == "transplant"].itertuples():
        own = opi.get((r.arm, r.src, r.j))
        if own is not None:
            rows.append((r.pool, r, own, _mis(O, r.arm, r.src, r.j, f"{r.pool}|transplant|{r.story_id}")))
    for (arm, pool), g in G[G.kind == "transplant"].groupby(["arm", "pool"]):
        k, p = int(g.k.iat[0]), int(g.p.iat[0])
        for s in sorted(G.src[(G.arm == arm) & (G.kind == "original")].unique()):
            w, own = ref.get((arm, p, s)), opi.get((arm, s, k))
            if w is not None and own is not None:
                rows.append((pool, w, own, _mis(O, arm, s, k, f"{pool}|original|{s}")))
    ids = {}
    tok = lambda t: ids.setdefault(t, sc.tok(t, add_special_tokens=False)["input_ids"])
    jobs = {}
    for _, w, own, mi in rows:
        jobs[("bos", w.text)] = ([sc.bos], tok(w.text))
        for o in [own, mi]:
            if o is not None:
                jobs[("x", w.text, o)] = ([sc.bos] + tok(O.opening[o]) + sc.sep, tok(w.text))
    print(f"phi windows: {len(rows)} (cell, window) rows", flush=True)
    bits = _bits(sc, jobs, "windows")
    out = []
    for pool, w, own, mi in rows:
        sb, sx = bits[("bos", w.text)], bits[("x", w.text, own)]
        sm = bits[("x", w.text, mi)] if mi is not None else np.nan
        tr = w.kind == "transplant"
        out.append(dict(pool=pool, kind=w.kind, window_id=w.window_id, arm=w.arm, story_id=w.story_id, src=w.src,
                        model=w.model, k=int(O.j[own]), l=w.l if tr else int(w.p) - int(O.j[own]), p=int(w.p),
                        h=w.h if tr else np.nan, mis_src=O.src[mi] if mi is not None else None,
                        s_bos=sb, s_x=sx, s_mis=sm, phi=(sb - sx) / sb, phi_mis=(sb - sm) / sb))
    D = pd.DataFrame(out)
    D["h"] = D.groupby("pool").h.transform("max")                 # originals take the cell's human contributions
    return D


def turns(sc, C, S, O):
    """C: contributions; S: stories; O: openings (for the sources and cuts). Every model turn after a grid cut."""
    from .units import cut_j, human_count
    G = S[S.cond.isin(["gt-hh", "gt-ha", "gt-ah"])].copy()
    G["k"] = G.k.astype(int); G["j"] = [int(cut_j(a, k)) for a, k in zip(G.arm, G.k)]
    G = G[G.j == G.k]
    G["h"] = [int(human_count(a, j)) for a, j in zip(G.arm, G.j)]
    hum = C[C.origin == "human"].sort_values(["story_id", "contribution"])
    hum = {s: g for s, g in hum.groupby("story_id")}
    ids = {}
    tok = lambda t: ids.setdefault(t, sc.tok(t, add_special_tokens=False)["input_ids"])

    def human_ctx(src, j):
        xi = []
        if src not in hum:
            return xi
        for t in hum[src].text[hum[src].contribution <= j]:
            xi += tok(t) + sc.sep
        return xi
    by = {s: g for s, g in C[C.story_id.isin(G.story_id)].groupby("story_id")}
    rows, jobs = [], {}
    for r in G.itertuples():
        mi = _mis(O, r.arm, r.source_story, r.j, f"turn|{r.story_id}")
        x_own = human_ctx(r.source_story, r.j)
        x_mis = human_ctx(O.src[mi], r.j) if mi is not None else None
        g = by[r.story_id]
        for t in g[g.contribution > r.j].itertuples():
            ti = tok(t.text)
            if not ti:
                continue
            key = (r.story_id, int(t.contribution))
            jobs[("bos",) + key] = ([sc.bos], ti); jobs[("x",) + key] = ([sc.bos] + x_own, ti)
            if x_mis is not None:
                jobs[("mis",) + key] = ([sc.bos] + x_mis, ti)
            rows.append(dict(story_id=r.story_id, contribution=key[1], cond=r.cond, arm=r.arm, model=r.story_model,
                             src=r.source_story, k=r.k, j=r.j, h=r.h, lag=key[1] - r.j, origin=t.origin,
                             mis_src=O.src[mi] if mi is not None else None))
    print(f"phi turns: {len(rows)} turns", flush=True)
    bits = _bits(sc, jobs, "turns")
    T = pd.DataFrame(rows)
    k = list(zip(T.story_id, T.contribution))
    T["s_bos"] = [bits[("bos",) + x] for x in k]
    T["s_x"] = [bits[("x",) + x] for x in k]
    T["s_mis"] = [bits.get(("mis",) + x, np.nan) for x in k]
    T["phi"], T["phi_mis"] = (T.s_bos - T.s_x) / T.s_bos, (T.s_bos - T.s_mis) / T.s_bos
    return T
