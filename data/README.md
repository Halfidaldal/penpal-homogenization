# Data

The ground truth of the homogenization study: the stories, and every metric computed from them by the pipeline (`scripts/b200.sh`, scripts 01–10). Current outputs: the run of 9–10 Dec 2026 on one B200 (`logs/run-2026-12-09/`, run script `run_2026-12-09.sh` there); the 4–7 Dec outputs are in `archive/run-2026-12-07-local/`. Not tracked by git: it holds participants' stories. Results from the earlier VM runs are in `analysis/vm_reference/`, not here.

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
| `AA-same` | 80 | two copies of one model (gpt-4o, Sonnet 4.5, Llama-3.3-70B, Qwen-2.5-72B), 20 each. The gpt-4o stories are the transplant's k = 0 runs (`control__gpt-4o__00-19`, same protocol); they replace the original gpt-4.1 stories, since the HA platform ran gpt-4o. Also the AI baseline (`k0pos`) of all three transplant arms |
| `AA-cross` | 101 | simulated pairs; `pairing` self (26) or cross (75). The 45 stories with gpt-4.1 in a seat were replaced on 9 Dec 2026 by gpt-4o stories of the same cells (`scripts/simulate_gpt4o_swap.py`, 20 turns, 28 words per turn, no empty turns); the old rows are in `archive/2026-12-08-gpt-4.1-swap/` |
| `sim-solo`, `sim-control` | 96 each | 12 Oct: one model alone, two copies |
| `gt-hh` (arm HHT) | 879 | HH openings continued by a model, cuts k = 1–8, 10, 14; batch 2 (8 new stories) without Claude. Its gpt-4.1 continuations were rerun with gpt-4o on 8 Dec 2026 (`growing_transplant_turns_gpt4o.csv`, same openings and cuts). |
| `gt-ha` (arm HAT) | 711 | human-opened HA stories continued by their own model, k = 1–10, 13, 14 |
| `gt-ah` (arm AHT) | 246 | AI-opened HA stories continued by their own model, k = 2, 4, 6, 8, 10, 14 (Sonnet 4.5 through OpenRouter) |

Simulated stories with fewer than 15 non-empty contributions are dropped.

## interim/

- `units/`: the text units every metric is computed on (`scripts/01_build_units.py`): `contributions` (one row per contribution, in true order), `story_texts` (full stories of the RQ1–2 conditions, with contribution spans and masked text), `windows` (with text and masked text), `openings` (the human opening of every transplant source at every grid cut). `story_texts_pron` and `windows_pron`: the same with PRON added to the content words (`--mask-pron`, robustness check).
- `seats` (`scripts/08_seat_units.py`): each writer's half of every natural story, contributions 1–16, for RQ1 on model output: `full` seats (eight turns) and `pos` units (two consecutive seat turns, sliding). `pool` is `COND|model` or `COND|human` for HA and AH, `COND|opener` or `COND|responder` otherwise; see `src/homog/seats.py`. `seats_pron`: the same with PRON added to the content words.
- `gemma_cross_story/`: per-token surprisal (bits) of every cross-story target alone and after each context, with each token's class and contribution, so the gains can be aggregated differently without rescoring. `gemma_cross_story_pron/`: the same for the pronoun-masked units.

## processed/

Keys: `story_id`; `story_id` + `contribution`; `window_id` (`wtype|pool|kind|story_id`); `opening_id` (`arm|src|j`).

| Table | One row per | RQ |
|---|---|---|
| `stories` | story: `cond`, `arm`, cut `k`, `story_model`, `pairing`, `source_story`, length, human words | all |
| `windows` | window. `wtype` `pos` (RQ1): sliding four-contribution windows (`first` = 1, 2, 3, …) up to each story's last contribution, `kind` = condition; the tests use `first` = 1, 5, 9, 13. `wtype` `grid` (RQ3–4): the cut × lag grid at cuts that end on a human turn (HHT every k, HAT odd k, AHT even k). `kind` transplant: pool `ARM\|kKK\|lLL`, contributions k+l to k+l+4; `kind` k0pos (AI baseline): pool `AA\|pPP`, arm `AA`, the AA-same stories at position p = 2–16, one pool shared by all three arms (`per_arm()` in `R/data.R` copies it into each); `kind` original: pool `ARM\|pPP`, the arm's source stories at the same contributions. `j` = last human contribution, `h` = human contributions, `writer` | 1, 3, 4 |
| `openings` | transplant opening | 3 |
| `xstory_pairs_natural` | (target, context) pair of whole stories within a pool (HH, HA, AH, HA+AH, AA-same, AA-cross, AAx-self, AAx-cross, sim-solo, sim-control); `measure` content, plain_fw or texture; `gain` in bits, `share` of the target's surprisal; `same_writer`: target and context share a writer (a model; HH stories never do) | 1, 2 |
| `xstory_contrib_natural` | the same pairs, per contribution of the target (where in the story) | 1 |
| `xstory_pairs_grid` | (target, context) pair of grid windows within a pool and kind; `source_target`, `source_context` = the human opening; `same_writer` as above | 3, 4 |
| `xstory_pairs_validity` | HHT lag-1 window with one sibling context (same opening, other model) and one same-writer context (same model, other opening); `relation` | 3 |
| `xstory_*_pron` | the four tables above and `xstory_pairs_seat`, scored on text masked with PRON added to the content words (`--mask-pron`): same pairs; `content` now includes pronouns and `texture` excludes them; robustness check for the form claim | 1–4 |
| `seats` | seat unit (`unit_id` = `unit\|pool\|story_id`): `unit` full or pos, `cond`, `seat` (opener, responder), `who` (human, model), `model`, `writer`, `first_turn`, `contributions` | 1 |
| `xstory_pairs_seat` | (target, context) pair of seat units within a pool, from other stories, any writer (`same_writer`); scored without the partner's turns (what a seat takes from its partner counts as its output); content, plain_fw, texture | 1 |
| `phi_windows` | grid cell and window (transplant, or original at the same position): `phi` given its own opening, `phi_mis` given another source's | 3, 4 |
| `phi_turns` | model turn of a transplant story at a grid cut: `phi` given the human turns up to the cut, `phi_mis` given another source's, by `lag` | 4 |
| `novelty_turns` | contribution: `novelty = s_m0 - s_bos` (Gemma-4-31B); `s_m1`–`s_m3` for transience and resonance | 4 |
| `wording_turns` | contribution: `wording = s_base - s_it` (Gemma-4-12B base against -it) | 3, 4 |

Embeddings (`processed/embeddings/`, key column(s), then `e0001 …`):

| Table | Rows | RQ |
|---|---|---|
| `qzhou_story` | full story of every RQ1–2 condition (518), 3584 dims | 1, 2 |
| `qzhou_window` | every window (22,861) | 1, 3, 4 |
| `qzhou_contrib` | every contribution (46,788) | 4 |
| `qzhou_opening` | every opening (1,046) | 4 |
| `qzhou_seat`, `cisr_seat` | every seat unit (`unit_id`); CISR on glyph-normalised text | 1 |
| `cisr_story`, `cisr_window`, `cisr_opening` | glyph-normalised text: RQ1–2 stories, grid windows (17,569), openings (1,046); 768 dims; supplementary | 1–4 |

How each metric is computed: the docstrings of `scripts/0*.py` and `src/homog/`.
