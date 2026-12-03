# Data

The condition folders and `raw/` hold the stories. `processed/` is temporary: only what the current main results of each RQ need, extracted from the UCloud VM backup by `scripts/temp_extract_main_data.py` (no model is run). It will be replaced by scripts that recompute these tables from the stories. Not tracked by git (participants' stories are behind it).

## human-human/, human-ai/, ai-ai/, ai-ai-cross/
The natural conditions of RQ1, in the `penpal-*` layout:
- `raw/`: HH and HA: `finished_stories_raw.csv`, every complete story in Firestore (`sessions_TEXT`, `story_data_TEXT`), downloaded 2 Dec 2026. AA-cross: `simulated_stories.csv`. AA has no raw file; its simulated stories exist only from `interim/` on.
- `interim/`: the cleaned stories (`scripts/clean_dataset.py`, copied from `penpal-emnlp`): 44 HH, 101 HA, 80 AA, 101 AA-cross. The first-round stories keep their original cleaned rows from `penpal-emnlp`, because the cleaning's GPT-4o-mini spell correction is not deterministic and every existing score was computed on that text. Added from the 2 Dec run: the new collection round, 8 HH stories (7 Oct to 13 Nov 2026) and 1 HA story (19 Oct 2026, gpt-4o). Left out: HH `X2iRgHKaWAgwzt9mfDzD` (2 Feb 2026), which the original cleaning excluded and the current one keeps; its ten exchanges took 76 seconds. The QC files are from the 2 Dec run.
- `processed/novelty_scores.csv`: the first-round stories with novelty scores, as read by the VM (`/work/12420199/v2/penpal-emnlp-acl`); identical to `penpal-emnlp`. The new stories are not in it yet.

## raw/
- `simulations/sim_v2_turns.csv`: the 12 Oct simulation (one model alone, two copies).
- `simulations/growing_transplant_turns.csv`: the growing transplant, 16 Oct and 3 Nov runs (HHT, HAT, gpt-4o controls), from `penpal-coling`.
- `simulations/growing_transplant_turns_batch2.csv`: the transplant of the remaining stories (`scripts/simulate_transplant.py`, 2 Dec 2026): HHT for the 8 new HH stories (gpt-4.1, Llama-3.3-70B, Qwen-2.5-72B; Claude Sonnet 4.5 is retired), HAT for the 19 human-opened HA stories the 16 Oct run did not sample and the 1 new one.

## processed/
In R: `source(here::here("R/data.R"))`, then `read_data("stories")` or `read_emb("qzhou_window", window_id %in% ids)`.

Keys: `story_id`; `story_id` + `contribution`; `window_id` (`wtype|pool|kind|story_id`); `opening_id` (`arm|src|j`).

| Table | One row per | RQ |
|---|---|---|
| `stories` | story: condition (HH, HA, AA-same, AA-cross, sim-solo, sim-control, gt-hh, gt-ha, gt-control), group, cut k, model, pairing (AA-cross: self / cross), source story, length, human words | all |
| `xstory_pairs_natural` | (target, context) pair, Gemma-4-31B cross-story gain; `measure` content / texture / plain_fw; `gain` in bits, `share` of the target's surprisal | 1, 2 |
| `windows` | RQ3 window, `wtype` w1 (model turns 1–5 after the opening) or late (contributions 16–20); `kind` transplant / original / k0pos (AI baseline); k, j, h, model | 3 |
| `openings` | human opening of the transplant | 3 |
| `xstory_pairs_transplant` | (target, context) pair for the RQ3 windows, with the source opening of target and context | 3 |
| `phi_windows` | RQ3 window: φ given its own opening (`phi`) and another source's (`phi_mis`) | 3 |
| `wording_turns` | transplant model turn or HH / HA turn: Gemma surprisal, base and instruction-tuned; wording score = `s_gemma_base - s_gemma_it` | 3 |
| `rq4_turns` | model turn after a human opening (HAT odd cuts): `lag`, and excess over AA-same turns at the same position: `nov_x` (novelty), `cont` (content position), `own` (own-source advantage), `w` (wording score) | 4 |
| `phi_turns` | model turn: φ given the human turns before the cut, by `lag` | 4 |

Embeddings (`embeddings/`, key column(s) then `e0001 …`):

| Table | Rows | RQ |
|---|---|---|
| `qzhou_story` | natural and 12 Oct simulated story, full text (3584 dims) | 1, 2 |
| `cisr_story` | the same stories (768 dims) | 1, 2 |
| `qzhou_window`, `cisr_window` | RQ3 window | 3 |
| `cisr_opening` | RQ3 opening | 3 |
| `qzhou_contrib` | model turns at lags 1, 2, 3, 4, 6, 8, 10, and every HH, HA and AA-same contribution | 4 (MMD) |

Not included, because the backup lacks it: QZhou embeddings of the fixed-position windows for "where in a story the sameness sits" (RQ1). They were computed on the VM without saving.
