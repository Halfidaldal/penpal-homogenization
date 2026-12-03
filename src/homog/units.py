"""Stories, contributions and the text units the metrics are computed on.

Contributions come from the cleaned stories (data/<condition>/interim) and the simulations (data/raw/simulations),
in true chronological order (VM scoring.penpal_stories and homog3/s01_stories.py):
  HH          starter_side decides which seat wrote first in each row
  HA, AH      author_1 (human) then author_2 (AI); an AI-opened story has an empty author_1 in its first row.
              The human-ai data are split by who opened the story: HA = human-opened, AH = AI-opened.
  AA-same     starter_side order; one model (model_id)
  AA-cross    starter_side order; model_starter / model_responder; pairing self or cross (is_self_pair)
  sim-solo, sim-control   the 12 Oct simulation (one model alone, two copies)
  gt-hh, gt-ha, gt-ah, gt-control   the growing transplant (16 Oct, 3 Nov, 2-3 Dec runs); gpt-4o controls only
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
TRANSPLANT_FILES = ["growing_transplant_turns.csv", "growing_transplant_turns_batch2.csv"]
MIN_CONTRIB = 15
ARMS = {"hh": "HHT", "ha": "HAT", "ah": "AHT", "control": "control"}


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
    return pd.DataFrame(dict(story_id=G.story_id, cond="gt-" + G.arm, contribution=G.contribution.astype(int),
                             origin=G.origin, contrib_model=model, pairing=None, text=G.text, story_model=G.model.map(norm),
                             source_story=src, k=G.k.astype(float), arm=G.arm.map(ARMS)))


def contributions():
    """One row per contribution of every story, in true order."""
    nat = pd.concat([_natural(c) for c in NATURAL], ignore_index=True)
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


def position_windows(C, S, size=5):
    """RQ1, where in the story: non-overlapping windows 1-5, 6-10, 11-15, 16-20 of every natural story."""
    nat = S[S.cond.isin(["HH", "HA", "AH", "AA-same", "AA-cross"])]
    by = {s: g for s, g in C[C.story_id.isin(nat.story_id)].groupby("story_id")}
    rows = []
    for s, cond in zip(nat.story_id, nat.cond):
        g = by[s]
        for a in range(1, 21, size):
            t = g[g.contribution.between(a, a + size - 1)].text
            if len(t) >= size - 1:
                rows.append(dict(wtype="pos", pool=f"pos|{a:02d}", kind=cond, arm=None, story_id=s, k=np.nan, j=np.nan,
                                 h=np.nan, src=s, model=S.set_index("story_id").story_model.get(s), first=a,
                                 last=a + size - 1, text=" ".join(t)))
    return rows


def transplant_windows(C, S):
    """RQ3 windows (VM lang/v4/windows_v4.py, main and late windows); j and h from cut_j and human_count.
      w1    contributions j+1 .. j+5 (model turns 1-5 after the opening), at the cuts that end on a human turn
            (HHT every k, HAT odd k, AHT even k)
      late  contributions 16 .. 20 for every cut; HA and AH originals (16-18 contributions) use their own last five
    kind: transplant | original (the source story, same positions) | k0pos (AI baseline at the same positions:
    HHT all AA-same; HAT the gpt-4o controls and the AA-same stories of its models Claude, Llama and Qwen; AHT the
    same without Claude, whose AH stories could not be continued)."""
    gt = S[S.cond.isin(["gt-hh", "gt-ha", "gt-ah"])].copy()
    gt["k"] = gt.k.astype(int)
    gt["j"] = [int(cut_j(a, k)) for a, k in zip(gt.arm, gt.k)]
    gt["h"] = [int(human_count(a, j)) for a, j in zip(gt.arm, gt.j)]
    aa = lambda models: S.story_id[(S.cond == "gt-control") | ((S.cond == "AA-same") & S.story_model.isin(models))].tolist()
    AI = {"HHT": S.story_id[S.cond == "AA-same"].tolist(), "HAT": aa(["claude-sonnet-4.5", "llama-70b", "qwen-72b"]),
          "AHT": aa(["llama-70b", "qwen-72b"])}
    SRC = {a: sorted(gt[gt.arm == a].source_story.unique()) for a in AI}
    model = S.set_index("story_id").story_model
    last = C.groupby("story_id").contribution.max()
    by = {s: g.set_index("contribution").text for s, g in C.groupby("story_id")}
    rows = []

    def add(wt, pool, kind, arm, s, k, j, h, a, b, m, src):
        t = by[s]; c = [i for i in range(a, b + 1) if i in t.index]
        if len(c) >= 4:
            rows.append(dict(wtype=wt, pool=pool, kind=kind, arm=arm, story_id=s, k=k, j=j, h=h, src=src, model=m,
                             first=a, last=b, text=" ".join(t[c])))
    for arm in AI:
        g = gt[gt.arm == arm]
        for k in sorted(g.k.unique()):
            j = int(cut_j(arm, k))
            if j != k:                                  # the cut ends on an AI turn: not a fair w1 cut
                continue
            h = int(human_count(arm, j)); P = f"w1|{arm}|k{k:02d}"
            for r in g[g.k == k].itertuples():
                add("w1", P, "transplant", arm, r.story_id, k, j, h, j + 1, j + 5, r.story_model, r.source_story)
            for s in SRC[arm]:
                add("w1", P, "original", arm, s, k, j, h, j + 1, j + 5, "original", s)
            for s in AI[arm]:
                add("w1", P, "k0pos", arm, s, k, j, h, j + 1, j + 5, model[s], s)
        for r in g.itertuples():
            add("late", f"late|{arm}|k{r.k:02d}", "transplant", arm, r.story_id, r.k, r.j, r.h, 16, 20, r.story_model, r.source_story)
        for s in SRC[arm]:
            e = int(last[s]); add("late", f"late|{arm}|ref", "original", arm, s, -1, -1, -1, e - 4, e, "original", s)
        for s in AI[arm]:
            add("late", f"late|{arm}|ref", "k0pos", arm, s, -1, -1, -1, 16, 20, model[s], s)
    return rows


def openings(C, W):
    """The human opening of each (arm, source, j): the source story's human contributions <= j."""
    op = W[W.kind.isin(["transplant", "original"]) & (W.j > 0)][["arm", "src", "j"]].drop_duplicates()
    hum = C[C.origin == "human"]
    op["opening"] = [" ".join(hum[(hum.story_id == s) & (hum.contribution <= j)].text) for s, j in zip(op.src, op.j)]
    op = op[op.opening != ""]
    op.insert(0, "opening_id", op.arm + "|" + op.src + "|" + op.j.astype(int).astype(str))
    return op.reset_index(drop=True)
