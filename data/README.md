# Data

The ground truth of the homogenization study: the stories, and every metric computed from them by the pipeline run on two B200 GPUs on 3 Dec 2026 (`scripts/b200.sh`, scripts 01–07, logs in `logs/`). Not tracked by git: it holds participants' stories. Results from the earlier VM runs are in `analysis/vm_reference/`, not here.

In R: `source(here::here("R/data.R"))`, then `read_data("stories")` or `read_emb("qzhou_window", window_id %in% ids)`.

## Stories (input)

| Folder | Contents |
|---|---|
| `human-human/`, `human-ai/` | `raw/finished_stories_raw.csv`: every complete story in Firestore (`sessions_TEXT`, `story_data_TEXT`), downloaded 2 Dec 2026. `interim/`: the cleaned stories (`scripts/clean_dataset.py`) and the text-quality QC files. |
| `ai-ai/`, `ai-ai-cross/` | `interim/`: the cleaned AA stories from `penpal-emnlp`; AA-cross also `raw/simulated_stories.csv`. AA has no raw file. |
| `raw/simulations/` | `sim_v2_turns.csv`: the 12 Oct simulation (one model alone, two copies). `growing_transplant_turns.csv`: the transplant of 16 Oct and 3 Nov. `growing_transplant_turns_batch2.csv`: the transplant of 2–3 Dec (`scripts/simulate_transplant.py`). |

The cleaned human stories keep their original cleaned text for the first collection round, because the cleaning's spell correction is not deterministic. From the 2 Dec cleaning come the new round's 8 HH stories (7 Oct to 13 Nov 2026) and 1 HA story (19 Oct 2026). Left out: HH `X2iRgHKaWAgwzt9mfDzD` (2 Feb 2026), which the original cleaning excluded; its ten exchanges took 76 seconds.

## Conditions

| `cond` | Stories | What they are |
|---|---|---|
| `HH` | 44 | two humans |
| `HA` | 60 | human and model, opened by the human |
| `AH` | 41 | human and model, opened by the model (gpt-4o 8, Llama 10, Qwen 11, Sonnet 4.5 12) |
| `AA-same` | 80 | two copies of one model (gpt-4.1, Sonnet 4.5, Llama-3.3-70B, Qwen-2.5-72B), 20 each |
| `AA-cross` | 101 | simulated pairs; `pairing` self (26) or cross (75) |
| `sim-solo`, `sim-control` | 96 each | 12 Oct: one model alone, two copies |
| `gt-hh` (arm HHT) | 879 | HH openings continued by a model, cuts k = 1–8, 10, 14; batch 2 (8 new stories) without Claude |
| `gt-ha` (arm HAT) | 711 | human-opened HA stories continued by their own model, k = 1–10, 13, 14 |
| `gt-ah` (arm AHT) | 174 | AI-opened HA stories continued by their own model, k = 2, 4, 6, 8, 10, 14; the 12 Sonnet-written ones are left out (Sonnet 4.5 is retired) |
| `gt-control` | 10 | gpt-4o alone, no human text (the HAT and AHT AI baseline with AA-same) |

Simulated stories with fewer than 15 non-empty contributions are dropped.

## interim/

- `units/`: the text units every metric is computed on (`scripts/01_build_units.py`): `contributions` (one row per contribution, in true order), `story_texts` (full stories of the RQ1–2 conditions, with contribution spans and masked text), `windows` (with text and masked text), `openings` (the human opening of each transplant source and cut).
- `gemma_cross_story/`: per-token surprisal (bits) of every cross-story target alone and after each context, with each token's class and contribution, so the gains can be aggregated differently without rescoring.

## processed/

Keys: `story_id`; `story_id` + `contribution`; `window_id` (`wtype|pool|kind|story_id`); `opening_id` (`arm|src|j`).

| Table | One row per | RQ |
|---|---|---|
| `stories` | story: `cond`, `arm`, cut `k`, `story_model`, `pairing`, `source_story`, length, human words | all |
| `windows` | window. `wtype`: `pos` (RQ1, contributions 1–5, 6–10, 11–15, 16–20 of every natural story; `kind` = condition), `w1` (RQ3, model turns 1–5 after the opening, at cuts that end on a human turn), `late` (RQ3, contributions 16–20). `kind`: transplant, original, k0pos (AI baseline). `j` = last human contribution, `h` = human contributions | 1, 3 |
| `openings` | transplant opening | 3 |
| `xstory_pairs_natural` | (target, context) pair of whole stories within a pool (HH, HA, AH, HA+AH, AA-same, AA-cross, AAx-self, AAx-cross, sim-solo, sim-control); `measure` content, plain_fw or texture; `gain` in bits, `share` of the target's surprisal | 1, 2 |
| `xstory_contrib_natural` | the same pairs, per contribution of the target (where in the story) | 1 |
| `xstory_pairs_transplant` | (target, context) pair of RQ3 windows within a pool and kind; `source_target`, `source_context` = the human opening | 3 |
| `phi_windows` | transplant or original window: `phi` given its own opening, `phi_mis` given another source's | 3 |
| `phi_turns` | model turn of a transplant story: `phi` given the human turns up to the cut, by `lag` | 4 |
| `novelty_turns` | contribution: `novelty = s_m0 - s_bos` (Gemma-4-31B); `s_m1`–`s_m3` for transience and resonance | 4 |
| `wording_turns` | contribution: `wording = s_base - s_it` (Gemma-4-12B base against -it) | 3, 4 |

Embeddings (`processed/embeddings/`, key column(s), then `e0001 …`):

| Table | Rows | RQ |
|---|---|---|
| `qzhou_story` | full story of every RQ1–2 condition (518), 3584 dims | 1, 2 |
| `qzhou_window` | every window (7,165) | 1, 3 |
| `qzhou_contrib` | every contribution (45,548) | 4 |
| `cisr_story`, `cisr_window`, `cisr_opening` | RQ1–2 stories, RQ3 windows (5,962), openings (974); 768 dims | 1–3 |

How each metric is computed: the docstrings of `scripts/0*.py` and `src/homog/`.
