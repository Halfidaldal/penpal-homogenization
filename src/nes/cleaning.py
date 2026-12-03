"""
Data cleaning and filtering functions.

This module handles:
- Schema normalization (author_1/author_2 with condition column)
- Spell-checking and edit distance filtering
- Story grouping and completeness filtering
- Exchange-aligned metadata and long-format exports

Firestore I/O lives in `nes.firestore_io` and deterministic text-quality QC
lives in `nes.text_qc`; both are re-exported here for backwards compatibility.
"""

from typing import Optional, List, Dict, Any
from uuid import uuid4
import re
import pandas as pd
import numpy as np

from .metadata import PAIRING_COLUMNS, derive_speaker_model
from .text_qc import (
    _text_quality_metrics,
    add_text_quality_qc,
    build_text_quality_story_summary,
    filter_by_text_quality_story_qc,
    drop_text_qc_flagged_rows,
)


# Provider type definitions
_COLUMN_RENAMES: Dict[str, Dict[str, str]] = {
    'human-ai': {
        'user': 'author_1',
        'ai': 'author_2',
        'full_user': 'full_author_1',
        'full_ai': 'full_author_2',
        'full_user_dot': 'full_author_1_dot',
        'full_ai_dot': 'full_author_2_dot',
    },
    'human-human': {
        'user': 'author_1',
        'user2': 'author_2',
        'full_user': 'full_author_1',
        'full_ai': 'full_author_2',
        'full_user_dot': 'full_author_1_dot',
        'full_ai_dot': 'full_author_2_dot',
    },
    'ai-ai': {},
}

_BASELINE_PATTERN = re.compile(
    r'^\s*this\s+is\s+the\s+story\s+of\b[\s:,\-.]*',
    re.IGNORECASE,
)

_FIRESTORE_EXPORTS = {
    'init_firestore',
    'download_stories_from_firestore',
    'delete_incomplete_stories_from_firestore',
}


def __getattr__(name: str) -> Any:
    """Lazy-load Firestore helpers so offline callers don't need firebase_admin."""
    if name in _FIRESTORE_EXPORTS:
        from . import firestore_io
        return getattr(firestore_io, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def normalize_columns(df: pd.DataFrame, experiment: str) -> pd.DataFrame:
    """
    Normalize column names to unified schema: author_1, author_2, condition.

    This should be called after loading/cleaning data to ensure consistent
    column names across experiments for comparative analysis.

    Args:
        df: Input DataFrame with experiment-specific column names
        experiment: Experiment name ('human-ai', 'human-human', or 'ai-ai')

    Returns:
        DataFrame with normalized columns
    """
    if experiment not in _COLUMN_RENAMES:
        raise ValueError(f"Unknown experiment: {experiment}")

    df = df.copy()
    df['condition'] = experiment
    rename_map = _COLUMN_RENAMES[experiment]
    if rename_map:
        df = df.rename(columns=rename_map)

    print(f"Normalized columns for {experiment} experiment")
    return df


def apply_spell_correction(
    df: pd.DataFrame,
    text_columns: List[str],
    api_key: str,
    preserve_raw_suffix: str = "_raw",
    edit_distance_suffix: str = "_edit_distance",
    edit_distance_threshold: Optional[int] = 70,
    skip_if_qc_flagged: bool = True,
) -> pd.DataFrame:
    """
    Apply LLM spell-correction to selected text columns.

    For each row in each target column the text is sent to GPT-4o-mini via
    `nes.process_spelling_openai.correct_spelling`. The original text is
    preserved in a `<column><preserve_raw_suffix>` column, the Levenshtein
    distance between original and corrected text is stored in
    `<column><edit_distance_suffix>`, and the column itself is replaced with
    the corrected text.

    Rows with text-quality QC flags on a given slot are not sent to the
    correction API (they are typically gibberish that the corrector cannot
    repair); their original text is retained and edit distance is set to 0.

    If `edit_distance_threshold` is provided, rows whose edit distance on any
    target column exceeds the threshold are marked in
    `spell_correction_excessive_edit` (boolean). They are not dropped here -
    downstream code or `filter_by_edit_distance` decides whether to drop them.

    Args:
        df: Input DataFrame.
        text_columns: Columns to spell-correct (e.g., ['author_1'] for HA,
            ['author_1', 'author_2'] for HH).
        api_key: OpenAI API key.
        preserve_raw_suffix: Suffix for the preserved original text column.
        edit_distance_suffix: Suffix for the per-row edit distance column.
        edit_distance_threshold: Optional Levenshtein cutoff for the audit flag.
        skip_if_qc_flagged: If True, skip API calls on rows where the slot's
            text_qc_flagged is True.

    Returns:
        DataFrame with corrected text + audit columns.
    """
    from nes.process_spelling_openai import correct_spelling, compute_edit_distance_values

    if not text_columns:
        return df.copy()
    missing = [c for c in text_columns if c not in df.columns]
    if missing:
        raise ValueError(f"Missing text columns for spell correction: {missing}")
    if not api_key:
        raise ValueError("api_key is required for spell correction")

    df = df.copy()
    excessive = pd.Series(False, index=df.index)

    for column in text_columns:
        raw_col = f"{column}{preserve_raw_suffix}"
        ed_col = f"{column}{edit_distance_suffix}"
        df[raw_col] = df[column]

        flag_col = f"{column}_text_qc_flagged"
        skip_mask = (
            df[flag_col].fillna(False).astype(bool)
            if (skip_if_qc_flagged and flag_col in df.columns)
            else pd.Series(False, index=df.index)
        )

        corrected = []
        n_calls = 0
        n_skipped = 0
        for idx, value in df[column].items():
            if skip_mask.loc[idx]:
                corrected.append(value)
                n_skipped += 1
                continue
            corrected.append(correct_spelling(value, api_key=api_key))
            n_calls += 1
        df[column] = corrected

        df[ed_col] = [
            compute_edit_distance_values(orig, corr)
            for orig, corr in zip(df[raw_col], df[column])
        ]

        if edit_distance_threshold is not None:
            excessive = excessive | (df[ed_col].fillna(0) > edit_distance_threshold)

        print(
            f"  Spell correction on '{column}': "
            f"{n_calls} API call(s), {n_skipped} skipped (qc-flagged), "
            f"mean edit distance = {df[ed_col].mean():.2f}"
        )

    df["spell_correction_excessive_edit"] = excessive
    if edit_distance_threshold is not None:
        n_excessive = int(excessive.sum())
        print(
            f"  Rows with edit distance > {edit_distance_threshold} flagged: "
            f"{n_excessive}/{len(df)} ({100*n_excessive/max(len(df), 1):.1f}%)"
        )
    return df


def filter_by_edit_distance(
    df: pd.DataFrame,
    threshold: int,
    column: str = "edit_distance",
) -> pd.DataFrame:
    """
    Filter rows based on edit distance threshold.

    Args:
        df: Input DataFrame
        threshold: Maximum edit distance to keep
        column: Name of the edit distance column

    Returns:
        Filtered DataFrame
    """
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found in DataFrame")

    n_before = len(df)
    filtered_df = df[df[column] <= threshold].copy()
    n_after = len(filtered_df)
    n_removed = n_before - n_after

    print(f"Edit distance filtering (threshold={threshold}):")
    print(f"  Before: {n_before} rows")
    print(f"  After: {n_after} rows")
    print(f"  Removed: {n_removed} rows ({100*n_removed/max(n_before, 1):.1f}%)")

    return filtered_df


def split_repeated_conversation_ids(
    df: pd.DataFrame,
    group_col: str = "conversation_id",
    expected_length: Optional[int] = None,
    source_col: str = "source_conversation_id",
) -> pd.DataFrame:
    """
    Split repeated Firestore conversation IDs into analysis story IDs.

    The flat Firestore downloader can emit multiple complete story slices with
    the same conversation_id when a source conversation contains 2x, 3x, ...
    the expected number of rows. Downstream analysis treats conversation_id as
    the story key, so repeated IDs need stable per-slice suffixes.
    """
    if expected_length is None:
        return df.copy()
    if group_col not in df.columns:
        raise ValueError(f"Expected '{group_col}' column in DataFrame")

    df = df.copy()
    df[source_col] = df[group_col]

    split_count = 0
    split_story_count = 0

    for group_value, group_index in df[df[group_col].notna()].groupby(group_col, sort=False).groups.items():
        indices = list(group_index)
        group_size = len(indices)
        if group_size <= expected_length or group_size % expected_length != 0:
            continue

        n_slices = group_size // expected_length
        split_count += 1
        split_story_count += n_slices

        for offset, idx in enumerate(indices):
            story_number = (offset // expected_length) + 1
            df.at[idx, group_col] = f"{group_value}__story_{story_number:02d}"

    if split_count:
        print(
            f"Split {split_count} repeated conversation_id value(s) into "
            f"{split_story_count} story instance IDs"
        )

    return df


def append_turn_numbers(df: pd.DataFrame, group_col: str = 'conversation_id') -> pd.DataFrame:
    """
    Append turn numbers within each conversation_id.

    Args:
        df: Input DataFrame with 'conversation_id' column
        group_col: Column to group stories by

    Returns:
        DataFrame with new 'turn' column
    """
    df_out = df.copy()
    df_out['turn'] = df_out.groupby(group_col).cumcount() + 1
    return df_out


def filter_by_respondent_id(
    df: pd.DataFrame,
    threshold: int = 12,
    column: str = "respondent_id",
) -> pd.DataFrame:
    """
    Filter DataFrame by respondent_id length.

    Args:
        df: Input DataFrame
        threshold: Required length of respondent_id string
        column: Name of the respondent ID column

    Returns:
        Filtered DataFrame (keeping only rows where len(respondent_id) == threshold)
    """
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found in DataFrame")

    n_before = len(df)
    respondent_ids = df[column].astype(str)
    filtered_df = df[
        (respondent_ids.str.len() == threshold) & ~respondent_ids.str.startswith("test-")
    ].copy()

    n_after = len(filtered_df)
    n_removed = n_before - n_after

    print(f"Filtering by respondent_id length={threshold}:")
    print(f"  Before: {n_before} rows")
    print(f"  After: {n_after} rows")
    print(f"  Removed: {n_removed} rows ({100*n_removed/max(n_before, 1):.1f}%)")

    return filtered_df


def build_full_story_text(df: pd.DataFrame, experiment: str = "human-ai") -> pd.DataFrame:
    """
    Build full_story, full_author_1, and full_author_2 columns by concatenating
    text within each conversation_id.

    Uses standardized column names: author_1, author_2, conversation_id.

    Args:
        df: DataFrame with author_1, author_2, conversation_id columns
        experiment: Experiment type, used as a fallback when no condition column is present

    Returns:
        DataFrame grouped by conversation_id with concatenated text columns
    """
    group_col = 'conversation_id'

    for required_col in ('author_1', 'author_2', group_col):
        if required_col not in df.columns:
            raise ValueError(f"Expected '{required_col}' column in DataFrame")

    def _normalize_story_text(value: Any) -> str:
        """Collapse embedded newlines so story text is built as a single line."""
        if pd.isna(value):
            return ''
        return ' '.join(str(value).split())

    def _concat_series(series: pd.Series) -> str:
        return ' '.join(
            text for text in series.map(_normalize_story_text).tolist() if text
        )

    def _concat_series_with_period(series: pd.Series) -> str:
        return ' '.join(
            f"{text}." for text in series.map(_normalize_story_text).tolist() if text
        )

    sort_columns = [group_col]
    if 'turn' in df.columns:
        sort_columns.append('turn')
    elif 'interaction_count' in df.columns:
        sort_columns.append('interaction_count')
    if 'timestamp' in df.columns:
        sort_columns.append('timestamp')

    ordered_df = df.sort_values(sort_columns, kind='stable').copy()

    metadata_columns = [
        'condition', 'language', 'client_id', 'workshop_id', 'timestamp',
        'respondent_id', 'respondent_id_u1', 'respondent_id_u2',
        'source_conversation_id',
        'interaction_count', 'starter', 'starter_side', 'starter_type',
        'author_1_type', 'author_2_type', 'llm_type', 'model_id', 'turn',
        *PAIRING_COLUMNS,
    ]

    def _row_slot_order(row: pd.Series) -> List[str]:
        condition = row.get('condition', experiment)
        condition = str(condition) if not pd.isna(condition) else experiment
        starter = row.get('starter_side', row.get('starter', 'author_1'))

        # Human-AI rows are stored as human input -> AI response for every
        # complete exchange. If the AI starts, the primer is an incomplete row
        # with only author_2 populated; appending non-empty slots in this order
        # still preserves chronology.
        if condition == 'human-ai':
            return ['author_1', 'author_2']

        if starter == 'author_2':
            return ['author_2', 'author_1']
        return ['author_1', 'author_2']

    def _build_chronological_story(grp: pd.DataFrame) -> str:
        parts = []
        for _, row in grp.iterrows():
            for slot in _row_slot_order(row):
                text = _normalize_story_text(row[slot])
                if text:
                    parts.append(text)
        return ' '.join(parts)

    records = []
    for conversation_id, grp in ordered_df.groupby(group_col, sort=False):
        record = {
            group_col: conversation_id,
            'full_author_1': _concat_series(grp['author_1']),
            'full_author_2': _concat_series(grp['author_2']),
        }

        for col in metadata_columns:
            if col in grp.columns:
                record[col] = grp[col].iloc[0]

        record['full_author_1_dot'] = _concat_series_with_period(grp['author_1'])
        record['full_author_2_dot'] = _concat_series_with_period(grp['author_2'])
        record['full_story'] = _build_chronological_story(grp)
        records.append(record)

    story_df = pd.DataFrame.from_records(records)
    print(f"Built full story text for {len(story_df)} stories")
    return story_df


def _strip_baseline(text: Any) -> Any:
    """Remove a leading story-prefix placeholder while preserving missing values."""
    if pd.isna(text):
        return text
    return _BASELINE_PATTERN.sub('', str(text), count=1).strip()


def clean_user_ai_start(
    df: pd.DataFrame,
    interaction_count: bool = True,
    max_turns: int = 10,
    experiment: str = "human-ai",
) -> pd.DataFrame:
    """
    Clean starter text and identify which author started.

    For human-ai experiment:
    - If author_1's first turn is ONLY "This is the story of" (no additional content),
      then author_2 (AI) started the story
    - If author_1's first turn has "This is the story of" + additional content,
      then author_1 (human) started the story

    Uses standardized column names: author_1, author_2.

    Args:
        df: Input DataFrame with author_1, author_2 columns
        interaction_count: Whether to filter by interaction_count column
        max_turns: Maximum turns to keep
        experiment: Experiment type ('human-ai' or 'human-human')

    Returns:
        Cleaned DataFrame with 'starter' column
    """
    min_content_length = 10  # Minimum chars beyond baseline to count as "started"
    group_col = 'conversation_id'

    df = append_turn_numbers(df, group_col=group_col)

    first_turns = df[df['turn'] == 1].drop_duplicates(subset=[group_col])
    remainders = first_turns['author_1'].map(
        lambda val: '' if pd.isna(val) else _strip_baseline(val)
    )
    starter_by_conv = pd.Series(
        np.where(remainders.str.len() < min_content_length, 'author_2', 'author_1'),
        index=first_turns[group_col].values,
    )
    df['starter'] = df[group_col].map(starter_by_conv).fillna('author_1')

    author_1_started = int((starter_by_conv == 'author_1').sum())
    author_2_started = int((starter_by_conv == 'author_2').sum())
    print(f"Starter detection: {author_1_started} author_1-started, {author_2_started} author_2-started")

    if interaction_count and 'interaction_count' in df.columns:
        df = df[df['interaction_count'] <= max_turns].copy()
    else:
        df = df[df['turn'] <= max_turns].copy()

    df['author_1'] = df['author_1'].map(_strip_baseline)
    df['author_2'] = df['author_2'].map(_strip_baseline)

    return df


def clean_ai_ai_data(df: pd.DataFrame, max_turns: int = 10) -> pd.DataFrame:
    """
    Clean AI-AI simulated data.

    Handles:
    - Removing "This is the story of" prefix from first turn
    - Filtering to max_turns
    - Adding metadata columns for compatibility with other conditions

    Args:
        df: Raw AI-AI simulation data with columns:
            turn, author_1, author_2, story_id, model_id, timestamp
        max_turns: Maximum turns per story (default 10)

    Returns:
        Cleaned DataFrame with standardized structure
    """
    df = df.copy()
    story_prefix = "This is the story of"

    print(f"Cleaning AI-AI data: {len(df)} rows, {df['story_id'].nunique()} stories")

    df['author_1'] = df['author_1'].str.replace(f"{story_prefix}\n", "", regex=False)
    df['author_1'] = df['author_1'].str.replace(story_prefix, "", regex=False).str.strip()
    df['author_2'] = df['author_2'].str.replace(story_prefix, "", regex=False).str.strip()

    if 'turn' in df.columns:
        df = df[df['turn'] <= max_turns].copy()

    story_ids = df['story_id'].dropna().unique()
    conversation_id_map = {
        story_id: f"conv_{uuid4().hex}"
        for story_id in story_ids
    }
    df['conversation_id'] = df['story_id'].map(conversation_id_map)
    df['starter'] = 'author_1'
    df['interaction_count'] = df['turn']

    n_prefixes_removed = len(df[df['turn'] == 1])
    print(f"Removed '{story_prefix}' prefix from {n_prefixes_removed} first turns")
    print(f"Generated opaque conversation IDs for {len(conversation_id_map)} stories")
    print(f"After cleaning: {len(df)} rows")

    return df


def _is_substantive_text(
    series: pd.Series,
    min_substantive_chars: int = 2,
) -> pd.Series:
    """
    Identify rows with substantive text after removing whitespace and punctuation.

    A minimum of two remaining word characters treats ".", "," or other
    punctuation-only cells as empty while still counting very short real content.
    """
    normalized = (
        series.fillna('')
        .astype(str)
        .str.strip()
        .str.replace(r'[\W_]+', '', regex=True)
    )
    return normalized.str.len() >= min_substantive_chars


def add_exchange_aligned_metadata(
    df: pd.DataFrame,
    experiment: Optional[str] = None,
    group_col: str = 'conversation_id',
    min_substantive_chars: int = 2,
) -> pd.DataFrame:
    """
    Add analysis-ready exchange metadata without changing stored author slots.

    Added columns:
    - author_1_type / author_2_type
    - complete_exchange
    - analysis_turn
    - starter_side
    - starter_type
    """
    if group_col not in df.columns:
        raise ValueError(f"Expected '{group_col}' column in DataFrame")
    if 'starter' not in df.columns:
        raise ValueError("Expected 'starter' column in DataFrame")

    df = df.copy()

    if 'condition' not in df.columns:
        if experiment is None:
            raise ValueError("Either provide 'experiment' or include a 'condition' column")
        df['condition'] = experiment

    if 'turn' not in df.columns:
        df = append_turn_numbers(df, group_col=group_col)

    author_1_type_map = {
        'human-ai': 'human',
        'human-human': 'human',
        'ai-ai': 'ai',
        'ai-ai-cross': 'ai',
    }
    author_2_type_map = {
        'human-ai': 'ai',
        'human-human': 'human',
        'ai-ai': 'ai',
        'ai-ai-cross': 'ai',
    }

    unknown_conditions = sorted(set(df['condition'].dropna().unique()) - set(author_1_type_map))
    if unknown_conditions:
        raise ValueError(f"Unknown condition(s): {unknown_conditions}")

    df['author_1_type'] = df['condition'].map(author_1_type_map)
    df['author_2_type'] = df['condition'].map(author_2_type_map)

    df['starter_side'] = df['starter']
    invalid_starters = sorted(set(df['starter_side'].dropna().unique()) - {'author_1', 'author_2'})
    if invalid_starters:
        raise ValueError(f"Invalid starter values: {invalid_starters}")

    df['starter_type'] = np.where(
        df['starter_side'].eq('author_1'),
        df['author_1_type'],
        df['author_2_type'],
    )

    author_1_substantive = _is_substantive_text(df['author_1'], min_substantive_chars=min_substantive_chars)
    author_2_substantive = _is_substantive_text(df['author_2'], min_substantive_chars=min_substantive_chars)
    df['complete_exchange'] = author_1_substantive & author_2_substantive

    ordered = df.sort_values([group_col, 'turn'], kind='stable').copy()
    pre_exchange_opener_row = ordered['turn'].eq(1) & ordered['complete_exchange']
    ordered['_contextualized_exchange'] = ordered['complete_exchange'] & ~pre_exchange_opener_row

    ordered['analysis_turn'] = (
        ordered.groupby(group_col)['_contextualized_exchange'].cumsum()
        .where(ordered['_contextualized_exchange'], pd.NA)
        .astype('Int64')
    )
    df['analysis_turn'] = ordered.sort_index()['analysis_turn']

    n_opener_rows = int(pre_exchange_opener_row.sum())
    complete_count = int(df['complete_exchange'].sum())
    incomplete_count = int((~df['complete_exchange']).sum())
    print(
        "Exchange alignment metadata added: "
        f"{complete_count} complete exchanges, {incomplete_count} incomplete rows, "
        f"{n_opener_rows} opener rows marked as pre-exchange (analysis_turn=NA)"
    )

    return df


def build_long_format_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert dyadic interaction rows into a long-format analysis export.

    Each interaction row becomes two contribution rows, one for each author slot.
    """
    required = [
        'conversation_id', 'condition', 'turn', 'analysis_turn',
        'author_1', 'author_2', 'author_1_type', 'author_2_type',
        'complete_exchange', 'starter_side', 'starter_type',
    ]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns for long-format export: {missing}")

    shared_columns = [
        'conversation_id', 'condition', 'turn', 'analysis_turn',
        'complete_exchange', 'starter_side', 'starter_type',
    ]
    shared_columns += [c for c in PAIRING_COLUMNS if c in df.columns]

    frames = []
    slot_specs = [
        ('author_1', 'author_1_type', 'author_2_type'),
        ('author_2', 'author_2_type', 'author_1_type'),
    ]

    for speaker_slot, speaker_type_col, partner_type_col in slot_specs:
        frame = df[shared_columns].copy()
        frame['speaker_slot'] = speaker_slot
        frame['speaker_type'] = df[speaker_type_col]
        frame['speaker_is_starter'] = df['starter_side'].eq(speaker_slot)
        frame['partner_type'] = df[partner_type_col]
        speaker_model = derive_speaker_model(df, frame['speaker_is_starter'])
        if speaker_model is not None:
            frame['speaker_model'] = speaker_model
        frame['text'] = df[speaker_slot]
        frames.append(frame)

    df_long = pd.concat(frames, ignore_index=True)
    df_long = df_long.sort_values(
        ['conversation_id', 'turn', 'speaker_slot'],
        kind='stable',
    ).reset_index(drop=True)

    print(f"Built long-format analysis export with {len(df_long)} rows")
    return df_long


def keep_complete_conversations(
    df: pd.DataFrame,
    group_col: str = 'conversation_id',
    expected_length: Optional[int] = None,
) -> pd.DataFrame:
    """
    Remove partial conversation fragments after row-level filtering.

    By default, the expected conversation length is inferred as the modal number
    of rows per conversation in the current DataFrame. This works well when a
    small number of corrupted or partially filtered stories remain alongside a
    dominant complete-story length.

    Args:
        df: Input DataFrame with repeated interaction rows per conversation
        group_col: Story identifier column
        expected_length: Required number of rows per conversation. If None,
            infer from the modal conversation length.

    Returns:
        DataFrame containing only complete conversations
    """
    if group_col not in df.columns:
        raise ValueError(f"Expected '{group_col}' column in DataFrame")

    df = df.copy()
    conversation_sizes = df.groupby(group_col).size()

    if conversation_sizes.empty:
        return df

    if expected_length is None:
        expected_length = int(conversation_sizes.mode().iloc[0])

    complete_ids = conversation_sizes[conversation_sizes == expected_length].index
    removed = conversation_sizes[conversation_sizes != expected_length]

    if len(removed) > 0:
        print(
            f"Dropping {len(removed)} incomplete conversation(s) with sizes "
            f"{removed.value_counts().sort_index().to_dict()} (expected {expected_length} rows)"
        )

    return df[df[group_col].isin(complete_ids)].copy()


def randomize_author_assignment(
    df: pd.DataFrame,
    group_col: str = 'conversation_id',
    seed: int = 42,
    swap_probability: float = 0.5,
) -> pd.DataFrame:
    """
    Randomly swap author_1 and author_2 for each story to remove starter confound.

    In conditions where author_1 always starts (human-human, ai-ai, ai-ai-cross),
    this introduces randomness matching the human-ai condition where starter was
    randomly assigned.

    When swapped:
    - author_1 <-> author_2 columns are swapped
    - starter column is updated to reflect who now has turn 1 content

    Args:
        df: DataFrame with author_1, author_2, conversation_id, starter columns
        group_col: Column to group stories by
        seed: Random seed for reproducibility
        swap_probability: Probability of swapping each story (default 0.5)

    Returns:
        DataFrame with randomized author assignment
    """
    df = df.copy()
    rng = np.random.default_rng(seed)

    story_ids = df[group_col].unique()
    swap_mask = rng.random(len(story_ids)) < swap_probability
    stories_to_swap = set(story_ids[swap_mask])

    n_swapped = len(stories_to_swap)
    n_total = len(story_ids)
    print(f"Author randomization: swapping {n_swapped}/{n_total} stories ({100*n_swapped/max(n_total, 1):.1f}%)")

    swap_rows = df[group_col].isin(stories_to_swap)
    df.loc[swap_rows, ['author_1', 'author_2']] = df.loc[swap_rows, ['author_2', 'author_1']].values

    if 'starter' in df.columns:
        original_starter = df.loc[swap_rows, 'starter'].copy()
        df.loc[swap_rows, 'starter'] = original_starter.map({
            'author_1': 'author_2',
            'author_2': 'author_1',
        })

    return df
