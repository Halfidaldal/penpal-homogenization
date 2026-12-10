"""Growing transplant, batch 2: continue every cleaned HH and HA story not yet in the transplant.

Same protocol as the 16 Oct / 3 Nov runs (penpal-coling/scripts/00c_simulate_growing_transplant.py): the first k
contributions of a real story are kept, and a self-pair of one model writes the rest of the 20 contributions;
same system prompt per turn, STORY_PREFIX as the starter's first input, temperature 1.0, max_tokens 40, echo strip,
random 2-5 word cut on every generated contribution; each seat keeps its own history.
  HHT: each HH story is continued twice, by two different models of HHT_MODELS.
  HAT: each human-opened HA story is continued by its own model (the one that wrote its AI turns).
  AHT: each AI-opened HA story (AH) is continued by its own model, at the even cuts k = 2, 4, 6, 8, 10, 14: these end
       on a human turn and hold h = k / 2 human contributions, matching HAT's odd cuts (added 3 Dec 2026).
  control: gpt-4o writing a whole story with no human text (k = 0), the AI baseline of HAT and AHT next to AA-same.
       The 16 Oct run made 10 (control__gpt-4o__00-09); 10 more (10-19) give gpt-4o 20, like every AA-same model
       (decided 18 Nov, run 3 Dec 2026).
These are the HH stories of the new collection round, and the 19 human-opened HA stories the 16 Oct run did not
sample (it took 10 per HA model) plus any new ones. HHT leaves Claude out and spreads the stories over
the three other AA models. Claude Sonnet 4.5 has left Anthropic's API but is still served on OpenRouter (Amazon
Bedrock), the route the platform used for Claude, so HA and AH stories written by it are continued with it there.
Sources: data/{human-human,human-ai}/interim/interaction_level_stories_filtered.csv (cleaned stories, in true turn
order); a story is to do if it is not a source_story in data/raw/simulations/growing_transplant_turns.csv.
API keys: .env in the repo root (OPENAI_API_KEY, ANTHROPIC_API_KEY, HF_API_KEY, OPENROUTER_API_KEY).
usage: python scripts/simulate_transplant.py dry-run | test | run [--workers-per-model 3] [--limit N]
"""
import argparse, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cross_sim.prompts import SystemPrompts  # noqa: E402
from cross_sim.providers import OpenAIProvider, get_provider, strip_input_echo, truncate_user_input  # noqa: E402

load_dotenv(ROOT / ".env")
CUTS = {"hh": [1, 2, 3, 4, 5, 6, 7, 8, 10, 14], "ha": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 14],   # as in the existing transplant
        "ah": [2, 4, 6, 8, 10, 14]}
N_CONTRIB = 20
SEED = 20261202
MODELS = {
    "gpt-4.1": dict(provider="openai", model_name="gpt-4.1-2025-04-14", env_key="OPENAI_API_KEY"),
    "llama-70b": dict(provider="huggingface", model_name="meta-llama/Llama-3.3-70B-Instruct",
                      base_url="https://router.huggingface.co/v1", env_key="HF_API_KEY"),
    "qwen-72b": dict(provider="huggingface", model_name="qwen/qwen-2.5-72b-instruct",
                     base_url="https://openrouter.ai/api/v1", env_key="OPENROUTER_API_KEY"),
    "gpt-4o": dict(provider="openai", model_name="gpt-4o", env_key="OPENAI_API_KEY"),
    "claude-sonnet-4.5": dict(provider="anthropic", model_name="anthropic/claude-sonnet-4.5",
                              base_url="https://openrouter.ai/api/v1", env_key="OPENROUTER_API_KEY"),
}
HA_OWN = {"1": "gpt-4o", "2": "claude-sonnet-4.5", "3": "llama-70b", "4": "qwen-72b"}   # HA / AH llm_type -> model
HHT_MODELS = ["gpt-4o", "llama-70b", "qwen-72b"]   # gpt-4.1 until 8 Dec 2026 (see simulate_gpt4o_swap.py)
CONTROLS = {"gpt-4o": range(10, 20)}
DONE_SOURCES = ROOT / "data" / "raw" / "simulations" / "growing_transplant_turns.csv"
OUTF = ROOT / "data" / "raw" / "simulations" / "growing_transplant_turns_batch2.csv"
lock = threading.Lock()


def _txt(v):
    t = "" if pd.isna(v) else str(v).strip()
    return None if t.lower() in {"", "nan", "none", "null"} else t


def sources():
    """HH, HA (human-opened) and AH (AI-opened) stories not yet transplanted, contributions in true order."""
    done = set(pd.read_csv(DONE_SOURCES).source_story.dropna().astype(str))
    out = []
    for cdir, cond in [("human-human", "HH"), ("human-ai", "HA")]:
        d = pd.read_csv(ROOT / "data" / cdir / "interim" / "interaction_level_stories_filtered.csv")
        for cid, g in d.sort_values(["conversation_id", "turn", "timestamp"]).groupby("conversation_id", sort=False):
            if str(cid) in done:
                continue
            sc = "AH" if cond == "HA" and g.starter.iat[0] == "author_2" else cond      # AI-opened HA story
            first = "author_2" if cond == "HH" and g.starter_side.iat[0] == "author_2" else "author_1"
            order = (first, "author_1" if first == "author_2" else "author_2")
            turns = [dict(speaker_type="ai" if cond == "HA" and slot == "author_2" else "human", text=t)
                     for _, r in g.iterrows() for slot in order if (t := _txt(r[slot]))]
            out.append(dict(story_id=str(cid), cond=sc, contributions=turns,
                            llm_type=str(int(g.llm_type.iat[0])) if cond == "HA" else None))
    return out


def plan():
    S = sources()
    rng = random.Random(SEED)
    hh = sorted([s for s in S if s["cond"] == "HH"], key=lambda s: s["story_id"])
    pairs = list(combinations(HHT_MODELS, 2)) * (len(hh) // 3 + 1)   # every story gets two different models
    rng.shuffle(pairs)
    jobs = []
    for s, pr in zip(hh, pairs):
        for k in CUTS["hh"]:
            for m in pr:
                jobs.append(dict(sid=f"hh__{s['story_id']}__k{k:02d}__{m}", arm="hh", source=s, k=k, model=m))
    for cond, arm in [("HA", "ha"), ("AH", "ah")]:
        for s in sorted([s for s in S if s["cond"] == cond and s["llm_type"] in HA_OWN], key=lambda s: s["story_id"]):
            m = HA_OWN[s["llm_type"]]
            for k in CUTS[arm]:
                jobs.append(dict(sid=f"{arm}__{s['story_id']}__k{k:02d}__{m}", arm=arm, source=s, k=k, model=m))
    for m, ids in CONTROLS.items():
        jobs += [dict(sid=f"control__{m}__{i:02d}", arm="control", source=None, k=0, model=m) for i in ids]
    return jobs


def gen(p, sp, inp, hist):
    err = None
    for a in range(5):
        try:
            return p.generate(system_prompt=sp, user_input=inp, history=hist or None, temperature=1.0, max_tokens=40)
        except Exception as e:  # noqa: BLE001
            err = e; time.sleep(2 * 2 ** a)
    raise err


def seed_openai(p, hist):
    """OpenAIProvider ignores `history`; create its thread pre-filled with this seat's history."""
    if isinstance(p, OpenAIProvider) and p.conversation_id is None:
        items = [{"type": "message", "role": m["role"], "content": m["content"]} for m in hist]
        p.conversation_id = p.client.conversations.create(metadata={"topic": "ai-ai-growing-transplant"}, items=items).id


def run_story(job):
    cfg = MODELS[job["model"]]
    key = os.environ[cfg["env_key"]]
    P = {s: get_provider(cfg["provider"], key, cfg["model_name"], cfg.get("base_url")) for s in "AB"}
    H = {"A": [], "B": []}
    rng = random.Random(f"{SEED}|{job['sid']}")
    src = job["source"]["contributions"] if job["source"] else []
    rows, last = [], ""
    for c in range(N_CONTRIB):
        seat = "A" if c % 2 == 0 else "B"
        turn = c // 2 + 1
        sp = SystemPrompts.get_system_prompt(turn)
        inp = SystemPrompts.STORY_PREFIX if c == 0 else last
        if c < job["k"]:
            text = src[c]["text"]; origin = "human" if src[c]["speaker_type"] == "human" else "ai_original"
        else:
            seed_openai(P[seat], H[seat])
            text = truncate_user_input(strip_input_echo(gen(P[seat], sp, inp, H[seat]), inp), rng.randint(2, 5))
            origin = "ai_sim"
        H[seat] += [{"role": "user", "content": inp}, {"role": "assistant", "content": text}]
        rows.append(dict(story_id=job["sid"], arm=job["arm"], source_story=job["source"]["story_id"] if job["source"] else None,
                         source_cond=job["source"]["cond"] if job["source"] else None, k=job["k"], model=job["model"], contribution=c + 1, turn=turn,
                         slot="author_1" if seat == "A" else "author_2", seat=seat, origin=origin, text=text))
        last = text
    df = pd.DataFrame(rows)
    with lock:
        df.to_csv(OUTF, mode="a", header=not OUTF.exists(), index=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["dry-run", "test", "run"])
    ap.add_argument("--workers-per-model", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0, help="run only the first N stories still to do")
    a = ap.parse_args()
    jobs = plan()
    done = set(pd.read_csv(OUTF).story_id) if OUTF.exists() else set()
    todo = [j for j in jobs if j["sid"] not in done]
    D = pd.DataFrame([{k: v for k, v in j.items() if k != "source"} for j in jobs])
    n = {arm: len({j["source"]["story_id"] for j in jobs if j["arm"] == arm}) for arm in CUTS}
    n["control"] = sum(j["arm"] == "control" for j in jobs)
    print(f"sources: {n}; {len(jobs)} stories planned ({len(done)} done), "
          f"{sum(N_CONTRIB - j['k'] for j in todo)} API calls to go")
    if len(D):
        print(D.groupby(["arm", "model"]).size().unstack(fill_value=0).to_string())
    if a.mode == "dry-run":
        return
    if a.mode == "test":     # one story per arm x model, at cut 2
        seen, t = set(), []
        for j in todo:
            if (j["arm"], j["model"]) not in seen and j["k"] == 2:
                seen.add((j["arm"], j["model"])); t.append(j)
        todo = t; print(f"test: {len(todo)} stories")
    if a.limit:
        todo = todo[:a.limit]; print(f"limit: {len(todo)} stories")
    sem = {m: threading.Semaphore(a.workers_per_model) for m in MODELS}

    def work(j):
        with sem[j["model"]]:
            try:
                run_story(j); print("ok", j["sid"], flush=True)
            except Exception as e:  # noqa: BLE001
                print("FAIL", j["sid"], repr(e)[:200], flush=True)
    with ThreadPoolExecutor(a.workers_per_model * len(MODELS)) as ex:
        list(ex.map(work, todo))
    print("all done")


if __name__ == "__main__":
    main()
