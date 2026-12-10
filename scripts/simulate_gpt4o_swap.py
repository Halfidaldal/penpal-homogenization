"""Replace every gpt-4.1 story in the HHT transplant and in AA-cross with a gpt-4o story (8 Dec 2026).

The HA platform ran gpt-4o, so gpt-4.1 leaves the data (Brain: 2026-12-08 gpt-4o replaces gpt-4.1 in AA-same).
  hht      every gpt-4.1 HHT story (source, cut k) is rerun with gpt-4o: the same human opening (its first k
           contributions, as stored), then gpt-4o writes the rest with run_story from simulate_transplant.py (same
           prompt, pacing, temperature 1.0, 40 tokens, echo strip, 2-5 word cut, own history per seat).
           Story id: the old id with gpt-4.1 -> gpt-4o.
           Writes data/raw/simulations/growing_transplant_turns_gpt4o.csv.
  aacross  every AA-cross cell with gpt-4.1 as starter or responder gets the same number of stories (as cleaned) with
           gpt-4o in that seat, from penpal-coling's single-story generator (src/cross_sim/simulate.py, unchanged).
           Writes data/ai-ai-cross/raw/simulated_stories_gpt4o.csv in the raw format (agent_1 = starter).
           Claude goes through OpenRouter, as in the transplant, since Sonnet 4.5 has left Anthropic's API.
  finalize (--part as for run) after the runs: clean the new AA-cross stories with scripts/clean_dataset.py (in a scratch copy, so the
           existing interim files are not overwritten), move every gpt-4.1 row of the transplant files and of
           data/ai-ai-cross/{raw,interim} to data/archive/2026-12-08-gpt-4.1-swap/, and add the new rows.
usage: python scripts/simulate_gpt4o_swap.py {dry-run,test,run,finalize} [--part hht aacross] [--workers 6]
"""
import argparse, json, random, shutil, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
import simulate_transplant as ST  # noqa: E402  (loads .env, MODELS, run_story)
from cross_sim.pairing import ModelPair  # noqa: E402
from cross_sim.providers import get_provider  # noqa: E402
from cross_sim.simulate import retry_with_backoff, simulate_single_story  # noqa: E402

SIM = ROOT / "data" / "raw" / "simulations"
GT_FILES = [SIM / f for f in ST.TRANSPLANT_FILES] if hasattr(ST, "TRANSPLANT_FILES") else \
    [SIM / "growing_transplant_turns.csv", SIM / "growing_transplant_turns_batch2.csv"]
HHT_OUT = SIM / "growing_transplant_turns_gpt4o.csv"
XC = ROOT / "data" / "ai-ai-cross"
XC_OUT = XC / "raw" / "simulated_stories_gpt4o.csv"
ARCHIVE = ROOT / "data" / "archive" / "2026-12-08-gpt-4.1-swap"
OLD, NEW = "gpt-4.1-2025-04-14", "gpt-4o"
SEED = 20261208
lock = threading.Lock()


# ---------------------------------------------------------------- HHT
def hht_jobs():
    G = pd.concat([pd.read_csv(f) for f in GT_FILES], ignore_index=True)
    G = G[(G.arm == "hh") & (G.model == "gpt-4.1")].sort_values(["story_id", "contribution"])
    jobs = []
    for sid, g in G.groupby("story_id", sort=True):
        k = int(g.k.iat[0]); h = g[g.contribution <= k]
        assert (h.origin == "human").all() and len(h) == k, sid
        src = dict(story_id=str(g.source_story.iat[0]), cond=str(g.source_cond.iat[0]),
                   contributions=[dict(speaker_type="human", text=t) for t in h.text])
        jobs.append(dict(sid=sid.replace("gpt-4.1", NEW), arm="hh", source=src, k=k, model=NEW))
    return jobs


def run_hht(jobs, workers):
    ST.OUTF = HHT_OUT                                       # run_story appends here
    done = set(pd.read_csv(HHT_OUT).story_id) if HHT_OUT.exists() else set()
    todo = [j for j in jobs if j["sid"] not in done]
    print(f"hht: {len(jobs)} stories, {len(done)} done, {sum(ST.N_CONTRIB - j['k'] for j in todo)} calls to go", flush=True)

    def work(j):
        try:
            ST.run_story(j); print("ok", j["sid"], flush=True)
        except Exception as e:  # noqa: BLE001
            print("FAIL", j["sid"], repr(e)[:200], flush=True)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(work, todo))


# ---------------------------------------------------------------- AA-cross
def xc_cells():
    """(starter, responder, n): the gpt-4.1 cells of the cleaned AA-cross data, with gpt-4o in place of gpt-4.1."""
    d = pd.read_csv(XC / "interim" / "interaction_level_stories_filtered.csv")
    s = d.groupby("conversation_id")[["model_starter", "model_responder"]].first()
    s = s[(s.model_starter == OLD) | (s.model_responder == OLD)]
    n = s.value_counts().sort_index()
    return [(a.replace(OLD, NEW), b.replace(OLD, NEW), int(c)) for (a, b), c in n.items()]


def provider(model_id):
    name = {"claude-sonnet-4-5-20250929": "claude-sonnet-4.5", "gpt-4o": "gpt-4o",
            "llama-70b": "llama-70b", "qwen-72b": "qwen-72b"}[model_id]
    c = ST.MODELS[name]
    return get_provider(c["provider"], ST.os.environ[c["env_key"]], c["model_name"], c.get("base_url"))


def run_xc(cells, workers, limit=None):
    done = set(pd.read_csv(XC_OUT).story_id) if XC_OUT.exists() else set()
    jobs = [(a, b, f"{a}__{b}__gpt4o_{i + 1:03d}") for a, b, n in cells for i in range(n)]
    todo = [j for j in jobs if j[2] not in done][: limit or None]
    print(f"aacross: {len(jobs)} stories, {len(done)} done, {len(todo) * 20} calls to go", flush=True)

    def work(j):
        a, b, sid = j
        try:
            random.seed(f"{SEED}|{sid}")                    # the generator draws its word cuts from `random`
            pair = ModelPair(starter=a, responder=b)
            df = retry_with_backoff(lambda: simulate_single_story(provider(a), provider(b), 10, sid, pair, 1.0, 40))
            with lock:
                df.to_csv(XC_OUT, mode="a", header=not XC_OUT.exists(), index=False)
            print("ok", sid, flush=True)
        except Exception as e:  # noqa: BLE001
            print("FAIL", sid, repr(e)[:200], flush=True)
    # random.seed is global, so the AA-cross stories run one at a time
    for j in todo:
        work(j)


# ---------------------------------------------------------------- finalize
def clean_new_xc():
    """Run scripts/clean_dataset.py on the new AA-cross stories only, in a scratch copy of the repo."""
    tmp = ROOT / "data" / "_scratch_clean_xc"
    shutil.rmtree(tmp, ignore_errors=True)
    for p in ["scripts", "src"]:
        shutil.copytree(ROOT / p, tmp / p, ignore=shutil.ignore_patterns("__pycache__"))
    cfg = (ROOT / "config.yaml").read_text().replace('active_experiment: "human-human"', 'active_experiment: "ai-ai-cross"')
    cfg = cfg.replace("experiments:\n", "experiments:\n  ai-ai-cross:\n    raw_dir: \"data/ai-ai-cross/raw\"\n"
                      "    interim_dir: \"data/ai-ai-cross/interim\"\n    processed_dir: \"data/ai-ai-cross/processed\"\n"
                      "    cleaning:\n      max_turns: 10\n", 1)
    (tmp / "config.yaml").write_text(cfg)
    (tmp / "data" / "ai-ai-cross" / "raw").mkdir(parents=True)
    shutil.copy(XC_OUT, tmp / "data" / "ai-ai-cross" / "raw" / "simulated_stories.csv")
    r = subprocess.run([sys.executable, "scripts/clean_dataset.py"], cwd=tmp, capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    if r.returncode:
        sys.exit("cleaning failed")
    return tmp / "data" / "ai-ai-cross" / "interim"


def finalize(parts):
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    # transplant: archive whole files, drop gpt-4.1 HHT rows; the new file is read via units.TRANSPLANT_FILES
    for f in GT_FILES if "hht" in parts else []:
        shutil.copy(f, ARCHIVE / f.name)
        d = pd.read_csv(f); m = (d.arm == "hh") & (d.model == "gpt-4.1")
        d[~m].to_csv(f, index=False); print(f.name, "removed", d[m].story_id.nunique(), "gpt-4.1 HHT stories")
    if "aacross" not in parts:
        return
    # AA-cross
    new = clean_new_xc()
    for sub in ["raw", "interim"]:
        (ARCHIVE / f"ai-ai-cross-{sub}").mkdir(exist_ok=True)
        for f in sorted((XC / sub).glob("*.csv")):
            if f.name == XC_OUT.name:
                continue
            shutil.copy(f, ARCHIVE / f"ai-ai-cross-{sub}" / f.name)
            d = pd.read_csv(f)
            if "model_starter" in d.columns:
                m = (d.model_starter == OLD) | (d.model_responder == OLD)
                gone = set(d.conversation_id[m]) if "conversation_id" in d.columns else set()
            else:                                            # long / full-text tables: by conversation id
                ids = pd.read_csv(ARCHIVE / "ai-ai-cross-interim" / "interaction_level_stories_filtered.csv")
                gone = set(ids.conversation_id[(ids.model_starter == OLD) | (ids.model_responder == OLD)])
                m = d.conversation_id.isin(gone)
            add = pd.read_csv(XC_OUT) if sub == "raw" else pd.read_csv(new / f.name)
            out = pd.concat([d[~m], add], ignore_index=True)
            out.to_csv(f, index=False)
            print(f"ai-ai-cross/{sub}/{f.name}: removed {int(m.sum())} rows, added {len(add)}")
    XC_OUT.unlink()                                          # now inside simulated_stories.csv
    shutil.rmtree(new.parents[2])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["dry-run", "test", "run", "finalize"])
    ap.add_argument("--part", nargs="+", default=["hht", "aacross"], choices=["hht", "aacross"])
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if a.mode == "finalize":
        return finalize(a.part)
    J, X = hht_jobs(), xc_cells()
    print(f"HHT: {len(J)} gpt-4.1 stories -> gpt-4o, {sum(ST.N_CONTRIB - j['k'] for j in J)} calls")
    print("AA-cross cells (starter > responder: stories):", ", ".join(f"{s}>{r}: {n}" for s, r, n in X),
          f"= {sum(n for *_, n in X)} stories")
    if a.mode == "dry-run":
        return
    if a.mode == "test":                                      # one HHT story at k = 14, one AA-cross story per cell
        if "hht" in a.part:
            run_hht([j for j in J if j["k"] == 14][:1], 1)
        if "aacross" in a.part:
            run_xc([(s, r, 1) for s, r, _ in X], 1)
        return
    if "hht" in a.part:
        run_hht(J, a.workers)
    if "aacross" in a.part:
        run_xc(X, 1)
    print("all done")


if __name__ == "__main__":
    main()
