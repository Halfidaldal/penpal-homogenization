# PENPAL homogenization

This repo turns the PENPAL stories into the metrics behind the homogenization paper. The paper asks whether stories written with or by language models are more alike than stories written by people (RQ1–2), how much a human opening changes a model's continuation (RQ3), and how long that effect lasts (RQ4). The repo computes the metrics only; the analyses live in `analysis/`.

## The data

The stories come from four sources: two people writing together (HH); a person and a model, opened by the person (HA) or by the model (AH); and two copies of a model, either the same model (AA-same) or two different ones (AA-cross). The transplant takes the first k contributions of a real story and lets a model write the rest. HHT continues HH stories, HAT continues HA stories and AHT continues AH stories, while gpt-4o stories with no human text serve as an AI baseline. `data/README.md` describes every file and table. `data/` is not in git, because it holds participants' writing.

## The pipeline

Script 01 cuts the stories into the units the metrics are computed on. These are the whole stories; sliding four-contribution windows over each natural story (where in the story); the cut × lag grid of the transplant, with the AI baseline and the original stories at the same positions; and the human openings. Everything after it runs on a GPU:

- **02**: QZhou embeddings of content, used for Vendi and MMD.
- **03**: CISR embeddings of style, on text with typographic glyphs normalised (supplementary).
- **04**: cross-story predictability. Gemma-4-31B reads one story and then another, and we measure how much easier the second becomes, on content words and on the text with content words masked. Contexts are drawn from any writer, so two stories by the same model count, as they do for Vendi and MMD; a column marks those pairs, so the analysis can separate one model repeating itself from stories converging across models.
- **05**: novelty of each contribution.
- **06**: φ, the share of a text's information that the human opening accounts for, against a control opening from another story.
- **07**: post-trained wording, Gemma-4-12B base against its instruction-tuned version.

The GPU produces only embeddings and per-token surprisal. Everything else is worked out from those on the CPU, so the measures can be changed without rescoring. How each metric is computed is in the docstrings of `scripts/` and `src/homog/`.

`scripts/b200.sh setup` builds the two Python environments and downloads the models. `scripts/b200.sh plan` builds the units and prints the pair counts without a GPU. `scripts/b200.sh run` runs everything. QZhou needs transformers 4.51.1 and the rest needs transformers 5, hence the two environments.

The data were prepared by two other scripts. `scripts/clean_dataset.py` cleans the stories downloaded from Firestore, and `scripts/simulate_transplant.py` generates transplant stories through the model APIs, with keys in `.env`.

## Reading the results in R

`source(here::here("R/data.R"))` gives `read_data("stories")` for any table in `data/processed/` and `read_emb("qzhou_story")` for the embeddings.
