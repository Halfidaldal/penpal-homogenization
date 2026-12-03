"""
Story-level metadata that every stage has to carry through.

Each stage of the pipeline whitelists the metadata columns it copies onto its
output, so a column that is not named in one of those lists is silently dropped
at that point. For the three original conditions that cost nothing: both
authors of an AI-AI story were the same model, so `model_id` said everything
there was to say.

The cross-model condition (`ai-ai-cross`) pairs two different models in one
story, which makes the pairing the experimental variable rather than a constant
per story. The columns below carry it, and a stage that drops them reduces the
condition to an undifferentiated block.

All of these are absent in `human-ai`, `human-human` and the original `ai-ai`,
so every use is guarded and the replication pipeline is unaffected.
"""

from typing import Optional

import pandas as pd

# Written by the cross-model simulation; see penpal-coling src/cross_sim.
PAIRING_COLUMNS = [
    "model_starter",    # model that wrote turn 1
    "model_responder",  # model that replied
    "pair_id",          # ordered cell, "starter>responder"
    "dyad_id",          # order-insensitive, shared by both directions
    "is_self_pair",     # both sides the same model
]


def derive_speaker_model(df: pd.DataFrame, is_starter: pd.Series) -> Optional[pd.Series]:
    """
    Which model wrote a given author slot.

    `randomize_author_assignment` swaps the author_1 / author_2 labels for
    about half of the stories, so the slot alone does not identify a model;
    only the starter/responder role does. Returns None when the pairing columns
    are absent, and NA for rows where the role is unknown.
    """
    if not {"model_starter", "model_responder"}.issubset(df.columns):
        return None

    role = pd.Series(is_starter, index=df.index).astype("boolean")
    model = pd.Series(pd.NA, index=df.index, dtype="object")
    model = model.mask((role == True).fillna(False), df["model_starter"])
    model = model.mask((role == False).fillna(False), df["model_responder"])
    return model


def speaker_model_for_slot(metadata: dict, slot: str):
    """Scalar form of derive_speaker_model, for per-conversation metadata dicts."""
    starter_side = metadata.get("starter_side")
    if starter_side is None or metadata.get("model_starter") is None:
        return pd.NA
    return metadata["model_starter"] if starter_side == slot else metadata.get("model_responder")
