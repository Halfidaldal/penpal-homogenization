"""Cross-story predictability (VM lang/xstory_split.py for whole stories, lang/v4/gpu_v4.py gemma for windows).

Within a pool, every target text is scored by Gemma alone, s(X | BOS), and after one context text from the same pool,
s(X | BOS + Y + "\n\n"). Each target gets M = 6 contexts drawn without replacement from the pool's texts of another
source and any writer, seeded by crc32 of the target's key; the same pairs are scored as plain and as masked text.
A pool's pairs are thus a random draw of the pool as it is, as for Vendi and MMD: AI stories by one model share a
writer, human stories never do, and that difference is part of what is measured. same_writer marks the pairs that
share one, so a model can split the gain into one model repeating itself and stories converging across writers.
Validity pairs (HHT, lag 1): one sibling context (same source, other model) and one same-writer context (same model,
other source) per target, for the instrument check (report to-do 0). The gain on a set of target
tokens is mean s(X | BOS) - mean s(X | Y) over those tokens; the share divides it by mean s(X | BOS).
Measures, by which tokens are counted:
  content   plain text, tokens overlapping a content word
  plain_fw  plain text, the other tokens (function words and punctuation)
  texture   masked text, tokens outside the POS tags (function words and punctuation), tag split of 18 Nov
Whole stories also get the gain per contribution (where in the story the shared material sits). Per-token bits are
returned so that other aggregations need no rescoring.
"""
import json, zlib
import numpy as np, pandas as pd
from .masking import overlaps, which

M = 6
VARIANTS = {"plain": ("text", "bounds"), "masked": ("masked", "masked_bounds")}


def shares(a, b):
    """Two writer labels ("+"-joined) share a writer if their label sets intersect."""
    return bool(set(a.split("+")) & set(b.split("+")))


def plan(groups, src):
    """groups: list of (seed key function, [ids]); src: id -> source.
    Returns [(target, context, group index)]: contexts from another source."""
    out = []
    for gi, (key, ids) in enumerate(groups):
        for x in ids:
            cand = sorted(y for y in ids if y != x and src[y] != src[x])
            if cand:
                r = np.random.default_rng(zlib.crc32(key(x).encode()))
                out += [(x, str(y), gi) for y in r.choice(cand, min(M, len(cand)), replace=False)]
    return out


def plan_validity(groups, src, writer):
    """Per target one sibling (same source, other writer) and one same-writer context (other source, same writer).
    Returns [(target, context, group index, relation)]."""
    out = []
    for gi, (key, ids) in enumerate(groups):
        for x in ids:
            r = np.random.default_rng(zlib.crc32(("valid|" + key(x)).encode()))
            for rel, ok in [("sibling", lambda y: src[y] == src[x] and not shares(writer[y], writer[x])),
                            ("same_writer", lambda y: src[y] != src[x] and writer[y] == writer[x])]:
                cand = sorted(y for y in ids if y != x and ok(y))
                if cand:
                    out.append((x, str(cand[r.integers(len(cand))]), gi, rel))
    return out


def _stats(b0, b1, sel):
    if not sel.any():
        return dict(s_bos=np.nan, gain=np.nan, share=np.nan, n_tok=0)
    s, g = float(b0[sel].mean()), float((b0[sel] - b1[sel]).mean())
    return dict(s_bos=s, gain=g, share=g / s, n_tok=int(sel.sum()))


def run(sc, units, plan, meta, by_contribution=False):
    """units: DataFrame indexed by id with text, masked, content_spans, tag_spans (JSON) and, for whole stories,
    contributions, bounds, masked_bounds. plan: [(target, context, group index, ...)] from plan or plan_validity.
    meta(x, y, gi) -> key columns of a pair. Returns (pairs, contributions, token_targets, token_pairs)."""
    pairs, contribs, tok_t, tok_p = [], [], [], []
    P = [p[:3] for p in plan]
    for variant, (col, bcol) in VARIANTS.items():
        need = sorted({i for x, y, _ in P for i in (x, y)})
        enc = {i: sc.encode(units[col][i]) for i in need}
        targets = sorted({x for x, _, _ in P})
        jobs = {("bos", x): ([sc.bos], enc[x][0]) for x in targets}
        jobs.update({("ctx", x, y): ([sc.bos] + enc[y][0] + sc.sep, enc[x][0]) for x, y, _ in P})
        keys = list(jobs); print(f"{variant}: {len(P)} pairs, {len(keys)} sequences", flush=True)
        bits = dict(zip(keys, sc.target_bits([jobs[k] for k in keys])))
        lab, cid = {}, {}
        for x in targets:
            offs = enc[x][1]
            if variant == "plain":
                a = overlaps(offs, json.loads(units.content_spans[x])); lab[x] = {"content": a, "plain_fw": ~a}
            else:
                lab[x] = {"texture": ~overlaps(offs, json.loads(units.tag_spans[x]))}
            cid[x] = which(offs, json.loads(units[bcol][x])) if by_contribution else None
            tok_t.append(dict(variant=variant, target=x, bits=bits[("bos", x)].astype(np.float32),
                              contribution_index=cid[x], **{f"is_{m}": v for m, v in lab[x].items()}))
        for x, y, gi in P:
            b0, b1, k = bits[("bos", x)], bits[("ctx", x, y)], meta(x, y, gi)
            tok_p.append(dict(variant=variant, target=x, context=y, group=gi, bits=b1.astype(np.float32)))
            for m, sel in lab[x].items():
                pairs.append(dict(measure=m, **k, **_stats(b0, b1, sel)))
                if by_contribution:
                    for c, num in enumerate(units.contributions[x]):
                        contribs.append(dict(measure=m, **k, contribution=int(num), **_stats(b0, b1, sel & (cid[x] == c))))
    return pd.DataFrame(pairs), pd.DataFrame(contribs), pd.DataFrame(tok_t), pd.DataFrame(tok_p)
