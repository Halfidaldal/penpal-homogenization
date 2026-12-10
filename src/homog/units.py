"""Stories, contributions and the text units the metrics are computed on.

Contributions come from the cleaned stories (data/<condition>/interim) and the simulations (data/raw/simulations),
in true chronological order (VM scoring.penpal_stories and homog3/s01_stories.py):
  HH          starter_side decides which seat wrote first in each row
  HA, AH      author_1 (human) then author_2 (AI); an AI-opened story has an empty author_1 in its first row.
              The human-ai data are split by who opened the story: HA = human-opened, AH = AI-opened.
  AA-same     starter_side order; one model (model_id)
  AA-cross    starter_side order; model_starter / model_responder; pairing self or cross (is_self_pair)
  sim-solo, sim-control   the 12 Oct simulation (one model alone, two copies)
  gt-hh, gt-ha, gt-ah   the growing transplant (16 Oct, 3 Nov, 2-3 Dec runs)
AA-same holds gpt-4o, not gpt-4.1 (Brain: 2026-12-08 gpt-4o replaces gpt-4.1 in AA-same): the HA platform ran gpt-4o,
so the 20 gpt-4.1 AA-same stories are dropped and the transplant's 20 gpt-4o controls (k = 0, control__gpt-4o__00-19;
same protocol: prompt, pacing, temperature 1.0, 40 tokens, echo strip, 2-5 word cut) take their place. The gpt-4.1
HHT and AA-cross stories were rerun with gpt-4o the same day (scripts/simulate_gpt4o_swap.py); gpt-4.1 is only in
data/archive.
Simulated stories with fewer than 15 non-empty contributions are dropped (as on the VM).
"""
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
INTERIM, PROCESSED = DATA / "interim", DATA / "processed"
MODEL_NAMES = {"gpt-4.1-2025-04-14": "gpt-4.1", "claude-sonnet-4-5-20250929": "claude-sonnet-4.5",
               "meta-llama/Llama-3.3-70B-Instruct": "llama-70b", "qwen/qwen-2.5-72b-instruct": "qwen-72b"}
HA_LLM = {1: "gpt-4o", 2: "claude-sonnet-4.5", 3: "llama-70b", 4: "qwen-72b"}
NATURAL = {"human-human": "HH", "human-ai": "HA", "ai-ai": "AA-same", "ai-ai-cross": "AA-cross"}
TRANSPLANT_FILES = ["growing_transplant_turns.csv", "growing_transplant_turns_batch2.csv",
                    "growing_transplant_turns_gpt4o.csv"]   # 8 Dec: gpt-4o HHT stories in place of gpt-4.1
MIN_CONTRIB = 15
ARMS = {"hh": "HHT", "ha": "HAT", "ah": "AHT"}


def cut_j(arm, k):
    """Last human contribution of a transplant cut at k. HHT: every contribution before the cut is human (j = k).
    HAT (human opened): human turns are the odd contributions; AHT (AI opened): the even ones. A cut that ends on
    an AI turn keeps the human turn before it."""
    k = np.asarray(k, int)
    return {"HHT": k, "HAT": np.where(k % 2 == 1, k, k - 1), "AHT": np.where(k % 2 == 0, k, k - 1)}[arm]


def human_count(arm, j):
    """Human contributions up to j."""
    j = np.asarray(j, int)
    return {"HHT": j, "HAT": (j + 1) // 2, "AHT": j // 2}[arm]


def norm(m):
    return None if m is None or (isinstance(m, float) and np.isnan(m)) else MODEL_NAMES.get(str(m), str(m))


def txt(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    t = str(v).strip()
    return None if t.lower() in {"", "nan", "none", "null"} else t


def _natural(cdir):
    base = NATURAL[cdir]
    d = pd.read_csv(DATA / cdir / "interim" / "interaction_level_stories_filtered.csv")
    d = d.sort_values([c for c in ["conversation_id", "turn", "timestamp"] if c in d.columns])
    rows = []
    for cid, g in d.groupby("conversation_id", sort=False):
        r0 = g.iloc[0]
        cond = "AH" if base == "HA" and r0.starter == "author_2" else base
        pairing = None
        if cond == "AA-cross":
            pairing = "self" if bool(r0.is_self_pair) else "cross"
        n = 0
        for _, r in g.iterrows():
            order = ("author_1", "author_2") if base == "HA" or r.get("starter_side") != "author_2" else ("author_2", "author_1")
            for slot in order:
                t = txt(r[slot])
                if t is None:
                    continue
                if base == "HA":
                    origin, model = ("human", None) if slot == "author_1" else ("ai", HA_LLM.get(int(r.llm_type)))
                elif base == "HH":
                    origin, model = "human", None
                elif cond == "AA-same":
                    origin, model = "ai", norm(r.model_id)
                else:
                    origin = "ai"; model = norm(r.model_starter if slot == r.starter_side else r.model_responder)
                n += 1
                rows.append(dict(story_id=str(cid), cond=cond, contribution=n, origin=origin, contrib_model=model,
                                 pairing=pairing, text=t))
    C = pd.DataFrame(rows)
    if base == "HA":
        C["story_model"] = C.story_id.map(d.groupby("conversation_id").llm_type.first().astype(int).map(HA_LLM).rename(index=str))
    elif base == "HH":
        C["story_model"] = None
    else:
        C["story_model"] = C.groupby("story_id").contrib_model.transform(lambda m: "+".join(sorted(set(m.dropna()))))
    C["source_story"], C["k"], C["arm"] = C.story_id, np.nan, None
    return C


def _sim():
    s = pd.read_csv(DATA / "raw" / "simulations" / "sim_v2_turns.csv")
    s = s[s.arm.isin(["solo", "control"])].assign(o=lambda d: d.slot.map({"author_1": 0, "author_2": 1}))
    s = s.sort_values(["story_id", "turn", "o"]).assign(text=lambda d: d.text.map(txt)).dropna(subset=["text"])
    s["contribution"] = s.groupby("story_id").cumcount() + 1
    return pd.DataFrame(dict(story_id=s.story_id, cond="sim-" + s.arm, contribution=s.contribution, origin="ai",
                             contrib_model=s.model.map(norm), pairing=None, text=s.text, story_model=s.model.map(norm),
                             source_story=s.story_id, k=np.nan, arm=None))


def _transplant(ha_model):
    G = pd.concat([pd.read_csv(DATA / "raw" / "simulations" / f) for f in TRANSPLANT_FILES], ignore_index=True)
    G = G[(G.arm != "control") | (G.model == "gpt-4o")]                     # the 16 Oct smoke-test controls are never used
    G["text"] = G.text.map(txt); G = G[G.text.notna()]
    G["contribution"] = G.contribution + (1 if G.contribution.min() == 0 else 0)
    src = G.source_story.where(G.source_story.notna(), G.story_id).astype(str)
    model = np.where(G.origin == "ai_sim", G.model.map(norm), np.where(G.origin == "ai_original", src.map(ha_model), None))
    ctl = (G.arm == "control").to_numpy()                                    # gpt-4o AA-same stories (see top)
    return pd.DataFrame(dict(story_id=G.story_id, cond=np.where(ctl, "AA-same", "gt-" + G.arm), contribution=G.contribution.astype(int),
                             origin=np.where(ctl, "ai", G.origin), contrib_model=model, pairing=None, text=G.text,
                             story_model=G.model.map(norm), source_story=src, k=np.where(ctl, np.nan, G.k.astype(float)),
                             arm=np.where(ctl, None, G.arm.map(ARMS))))


def contributions():
    """One row per contribution of every story, in true order."""
    nat = pd.concat([_natural(c) for c in NATURAL], ignore_index=True)
    nat = nat[~((nat.cond == "AA-same") & (nat.story_model == "gpt-4.1"))]   # replaced by gpt-4o (see top)
    ha_model = nat[nat.cond.isin(["HA", "AH"])].groupby("story_id").story_model.first()
    sim = pd.concat([_sim(), _transplant(ha_model)], ignore_index=True)
    n = sim.groupby("story_id").contribution.size()
    sim = sim[sim.story_id.map(n) >= MIN_CONTRIB]
    C = pd.concat([nat, sim], ignore_index=True).sort_values(["story_id", "contribution"]).reset_index(drop=True)
    C["n_words"] = C.text.str.split().str.len()
    return C


def stories(C):
    """One row per story."""
    S = C.groupby("story_id", sort=False).agg(cond=("cond", "first"), arm=("arm", "first"), k=("k", "first"),
                                              story_model=("story_model", "first"), pairing=("pairing", "first"),
                                              source_story=("source_story", "first"), n_contrib=("contribution", "size"),
                                              n_words=("n_words", "sum")).reset_index()
    S["human_words"] = S.story_id.map(C[C.origin == "human"].groupby("story_id").n_words.sum()).fillna(0).astype(int)
    return S


def pools(S):
    """Comparison pools for the whole-story metrics (RQ1, RQ2): name -> story ids. HA+AH pools the human-ai data
    as collected (for continuity with earlier results)."""
    P = {c: S.story_id[S.cond == c].tolist() for c in ["HH", "HA", "AH", "AA-same", "AA-cross", "sim-solo", "sim-control"]}
    P["HA+AH"] = S.story_id[S.cond.isin(["HA", "AH"])].tolist()
    P["AAx-self"] = S.story_id[(S.cond == "AA-cross") & (S.pairing == "self")].tolist()
    P["AAx-cross"] = S.story_id[(S.cond == "AA-cross") & (S.pairing == "cross")].tolist()
    return P


def window_text(C, story_id, first, last, min_contrib=4):
    t = C[(C.story_id == story_id) & C.contribution.between(first, last)].text
    return " ".join(t) if len(t) >= min_contrib else None


def position_windows(C, S, size=4):
    """RQ1, where in the story: sliding windows of four contributions (1-4, 2-5, 3-6, ...) over every natural story,
    up to the story's last contribution (HH 20, AA 19-20, HA 16-18, AH 17). Four contributions hold two human and two
    model turns in HA and AH. The figure uses every window; the tests use the non-overlapping 1-4, 5-8, 9-12 and
    13-16 (first = 1, 5, 9, 13), which every story has. A window needs at least three non-empty contributions."""
    nat = S[S.cond.isin(["HH", "HA", "AH", "AA-same", "AA-cross"])]
    by = {s: g for s, g in C[C.story_id.isin(nat.story_id)].groupby("story_id")}
    rows = []
    for s, cond in zip(nat.story_id, nat.cond):
        g = by[s]
        for a in range(1, int(g.contribution.max()) - size + 2):
            t = g[g.contribution.between(a, a + size - 1)].text
            if len(t) >= size - 1:
                rows.append(dict(wtype="pos", pool=f"pos|{a:02d}", kind=cond, arm=None, story_id=s, k=np.nan, j=np.nan,
                                 h=np.nan, src=s, model=S.set_index("story_id").story_model.get(s), first=a,
                                 last=a + size - 1, text=" ".join(t)))
    return rows


def writer(S):
    """Who wrote each story, for the same_writer flag of the cross-story pairs: story_id -> labels joined by "+"; two
    texts share a writer if their label sets intersect. HH: the story's own two humans (never
    shared); HA, AH: the model (their human halves are different people); AA-cross: both models; every other story:
    its model."""
    w = S.story_model.where(S.cond != "HH", "human:" + S.story_id.astype(str))
    return dict(zip(S.story_id, w.fillna("unknown:" + S.story_id.astype(str))))


def grid_windows(C, S, size=5, last_pos=16):
    """RQ3-RQ4 cut x lag grid (Brain: 2026-11-18 RQ3-RQ4 grid redesign; VM lang/grid/grid_prep.py, 22 Nov 2026).
    Only cuts that end on a human turn (HHT every k, HAT odd k, AHT even k; j = k). Every five-contribution window of
    every transplant story gets the cut k and the lag l (model turns since the last human contribution):
      transplant  pool ARM|kKK|lLL, contributions k + l .. k + l + 4, l = 1 .. last_pos - k (position p = k + l)
      k0pos       pool AA|pPP, arm AA, p = 2 .. last_pos: the AI baseline at the same contributions, one pool for all
                  three arms: the AA-same stories (Claude, gpt-4o, Llama, Qwen). R/data.R per_arm() copies it into
                  each arm.
      original    pool ARM|pPP: the arm's source stories at the same contributions (HA, AH originals, 16-18
                  contributions, stop early: a window needs >= 4 of its 5 contributions)
    RQ3 is the lag-1 row across cuts, RQ4 the lags within a cut; lag 2 is the robustness window.
    writer: transplant and k0pos the model; HA / AH original the HA story's model; HH original human:<story>."""
    gt = S[S.cond.isin(["gt-hh", "gt-ha", "gt-ah"])].copy()
    gt["k"] = gt.k.astype(int)
    gt["j"] = [int(cut_j(a, k)) for a, k in zip(gt.arm, gt.k)]
    gt = gt[gt.j == gt.k]                                 # cuts that end on an AI turn are not grid cuts
    gt["h"] = [int(human_count(a, j)) for a, j in zip(gt.arm, gt.j)]
    AA = S.story_id[S.cond == "AA-same"].tolist()
    SRC = {a: sorted(gt[gt.arm == a].source_story.unique()) for a in ["HHT", "HAT", "AHT"]}
    model, wr = S.set_index("story_id").story_model, writer(S)
    by = {s: g.set_index("contribution").text for s, g in C.groupby("story_id")}
    rows = []

    def add(pool, kind, arm, s, k, l, p, h, m, src, w):
        t = by[s]; c = [i for i in range(p, p + size) if i in t.index]
        if len(c) >= size - 1:
            rows.append(dict(wtype="grid", pool=pool, kind=kind, arm=arm, story_id=s, k=k, l=l, p=p, j=k, h=h, src=src,
                             model=m, writer=w, first=p, last=p + size - 1, text=" ".join(t[c])))
    for p in range(2, last_pos + 1):
        for s in AA:
            add(f"AA|p{p:02d}", "k0pos", "AA", s, -1, -1, p, -1, model[s], s, model[s])
    for arm in SRC:
        for r in gt[gt.arm == arm].itertuples():
            for l in range(1, last_pos - r.k + 1):
                add(f"{arm}|k{r.k:02d}|l{l:02d}", "transplant", arm, r.story_id, r.k, l, r.k + l, r.h, r.story_model,
                    r.source_story, r.story_model)
        for p in range(2, last_pos + 1):
            for s in SRC[arm]:
                add(f"{arm}|p{p:02d}", "original", arm, s, -1, -1, p, -1, "original", s, wr[s])
    return rows


def openings(C, W):
    """The human opening of each (arm, source, j): the source story's human contributions <= j, for every source of
    the arm (its original windows) at every grid cut of the arm (so the per-cell original windows have one too)."""
    t = W[W.kind == "transplant"]
    cuts = t.groupby("arm").k.unique()
    srcs = W[W.kind == "original"].groupby("arm").src.unique()
    op = pd.DataFrame([dict(arm=a, src=s, j=int(k)) for a in cuts.index for s in srcs.get(a, []) for k in sorted(cuts[a])])
    hum = C[C.origin == "human"]
    hum = {s: g.sort_values("contribution") for s, g in hum.groupby("story_id")}
    op["opening"] = [" ".join(hum[s].text[hum[s].contribution <= j]) if s in hum else "" for s, j in zip(op.src, op.j)]
    op = op[op.opening != ""]
    op.insert(0, "opening_id", op.arm + "|" + op.src + "|" + op.j.astype(str))
    return op.reset_index(drop=True)
