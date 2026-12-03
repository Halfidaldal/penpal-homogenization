"""Novelty, transience and resonance inputs per contribution (VM homog3/s02_ntr.py).

For contribution j of a story (tokens in running text, src/homog/lm.py):
  s_bos = s(T_j | BOS)        s_m0 = s(T_j | contributions < j)        s_mm = s(T_j | contributions < j - m), m = 1, 2, 3
novelty = s_m0 - s_bos (how much less predictable the contribution is given the story than alone);
transience(t) = s_m0[t+1] - s_m1[t+1]; resonance at distance h(t) = s_m{h-1}[t+h] - s_m{h}[t+h].
"""
import pandas as pd


def score(sc, C):
    """C: contributions (story_id, contribution, text), in order within each story."""
    flat = lambda parts: [x for p in parts for x in p]
    jobs, keys, rows = [], [], []
    for sid, g in C.groupby("story_id", sort=False):
        ids = [sc.ids(t, i) for i, t in enumerate(g.text)]
        for j, c in enumerate(g.contribution):
            jobs.append(([sc.bos], ids[j])); keys.append((sid, c, "bos"))
            for m in range(min(4, j + 1)):
                jobs.append(([sc.bos] + flat(ids[:j - m]), ids[j])); keys.append((sid, c, f"m{m}"))
            rows.append(dict(story_id=sid, contribution=int(c), n_tok=len(ids[j])))
    print(f"novelty: {len(rows)} contributions, {len(jobs)} sequences", flush=True)
    bits = {k: float(b.mean()) for k, b in zip(keys, sc.target_bits(jobs))}
    R = pd.DataFrame(rows)
    for name in ["bos", "m0", "m1", "m2", "m3"]:
        R[f"s_{name}"] = [bits.get((s, c, name)) for s, c in zip(R.story_id, R.contribution)]
    R["novelty"] = R.s_m0 - R.s_bos
    return R
