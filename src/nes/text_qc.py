"""
Deterministic text-quality QC metrics, story-level summaries, and filters.
"""

from typing import List, Dict, Any
import re
import pandas as pd


_LETTER_RE = re.compile(r'[^\W\d_]', re.UNICODE)
_WORD_RE = re.compile(r'[A-Za-zÀ-ÖØ-öø-ÿ]+')
_KEYBOARD_PATTERN_RE = re.compile(
    r'asdf|sdf|dfg|fgh|jkl|klj|qwer|wert|zxc|xcv|lkj|dflk|fkl|kldf|dfjk|jkas|ælk|ølk',
    re.IGNORECASE,
)
_VOWELS = set('aeiouyæøå')


def _text_quality_metrics(value: Any) -> Dict[str, Any]:
    """Compute deterministic character, word, symbol, and gibberish metrics."""
    text = '' if pd.isna(value) else str(value)
    stripped = text.strip()
    no_space = re.sub(r'\s+', '', stripped)
    letters = _LETTER_RE.findall(stripped)
    words = _WORD_RE.findall(stripped.lower())
    keyboard_pattern_chars = sum(
        len(match.group(0)) for match in _KEYBOARD_PATTERN_RE.finditer(stripped)
    )

    nonspace_chars = len(no_space)
    letter_chars = len(letters)
    word_chars = sum(len(word) for word in words)
    word_count = len(words)
    symbol_chars = sum(1 for char in no_space if not char.isalnum())
    long_no_vowel_tokens = sum(
        len(word) >= 8 and not any(char in _VOWELS for char in word)
        for word in words
    )
    longest_token_chars = max((len(word) for word in words), default=0)
    vowel_word_count = sum(any(char in _VOWELS for char in word) for word in words)

    return {
        'char_count': len(stripped),
        'nonspace_chars': nonspace_chars,
        'letter_chars': letter_chars,
        'word_chars': word_chars,
        'word_count': word_count,
        'alpha_ratio': letter_chars / max(nonspace_chars, 1),
        'symbol_ratio': symbol_chars / max(nonspace_chars, 1),
        'keyboard_pattern_ratio': keyboard_pattern_chars / max(letter_chars, 1),
        'word_vowel_ratio': vowel_word_count / max(word_count, 1),
        'long_no_vowel_tokens': long_no_vowel_tokens,
        'longest_token_chars': longest_token_chars,
    }


def add_text_quality_qc(
    df: pd.DataFrame,
    text_columns: List[str],
    group_col: str = 'conversation_id',
    min_substantive_chars: int = 3,
    min_alpha_ratio: float = 0.45,
    max_symbol_ratio: float = 0.35,
    max_keyboard_pattern_ratio: float = 0.12,
    min_word_vowel_ratio: float = 0.35,
    long_token_chars: int = 24,
    min_word_count_for_vowel_check: int = 3,
) -> pd.DataFrame:
    """
    Add deterministic text-quality QC columns without changing text.

    The goal is to flag likely invalid/test/gibberish inputs for audit and
    story-level exclusion. This is deliberately not a spell-correction step.
    Ordinary spelling mistakes remain in the analysis text.
    """
    if group_col not in df.columns:
        raise ValueError(f"Expected '{group_col}' column in DataFrame")
    missing = [column for column in text_columns if column not in df.columns]
    if missing:
        raise ValueError(f"Missing text columns for QC: {missing}")

    df = df.copy()
    slot_flag_columns = []
    slot_reason_columns = []

    for column in text_columns:
        metrics = pd.DataFrame.from_records(
            df[column].map(_text_quality_metrics).tolist(),
            index=df.index,
        )
        prefix = f'{column}_text_qc_'
        for metric_column in metrics.columns:
            df[f'{prefix}{metric_column}'] = metrics[metric_column]

        protocol_empty = pd.Series(False, index=df.index)
        if column == 'author_1' and {'starter', 'turn'}.issubset(df.columns):
            protocol_empty = (
                df['starter'].eq('author_2')
                & df['turn'].eq(1)
                & df[f'{prefix}word_chars'].lt(min_substantive_chars)
            )

        non_substantive = (
            df[f'{prefix}word_chars'].lt(min_substantive_chars)
            & ~protocol_empty
        )
        low_alpha = (
            df[f'{prefix}nonspace_chars'].ge(min_substantive_chars)
            & df[f'{prefix}alpha_ratio'].lt(min_alpha_ratio)
        )
        high_symbols = (
            df[f'{prefix}nonspace_chars'].ge(min_substantive_chars)
            & df[f'{prefix}symbol_ratio'].gt(max_symbol_ratio)
        )
        keyboard_smash = (
            df[f'{prefix}keyboard_pattern_ratio'].gt(max_keyboard_pattern_ratio)
            | df[f'{prefix}long_no_vowel_tokens'].ge(2)
            | (
                df[f'{prefix}longest_token_chars'].ge(long_token_chars)
                & df[f'{prefix}keyboard_pattern_ratio'].gt(0)
            )
        )
        low_vowels = (
            df[f'{prefix}word_count'].ge(min_word_count_for_vowel_check)
            & df[f'{prefix}word_vowel_ratio'].lt(min_word_vowel_ratio)
        )

        flag_column = f'{prefix}flagged'
        reason_column = f'{prefix}reasons'
        df[flag_column] = non_substantive | low_alpha | high_symbols | keyboard_smash | low_vowels

        reasons = pd.Series('', index=df.index, dtype='object')
        for mask, reason in [
            (non_substantive, 'non_substantive'),
            (low_alpha, 'low_alpha_ratio'),
            (high_symbols, 'high_symbol_ratio'),
            (keyboard_smash, 'keyboard_smash_pattern'),
            (low_vowels, 'low_word_vowel_ratio'),
        ]:
            reasons = reasons.mask(mask, reasons + reason + ';')
        reasons = reasons.str.rstrip(';')
        reasons = reasons.mask(protocol_empty & reasons.eq(''), 'protocol_empty')
        df[reason_column] = reasons

        slot_flag_columns.append(flag_column)
        slot_reason_columns.append(reason_column)

    df['text_qc_flagged'] = df[slot_flag_columns].any(axis=1)

    reason_lists = zip(*(df[col].tolist() for col in slot_reason_columns))
    df['text_qc_reasons'] = [
        '|'.join(
            f'{col}:{reason}'
            for col, reason in zip(text_columns, row_reasons)
            if isinstance(reason, str) and reason and reason != 'protocol_empty'
        )
        for row_reasons in reason_lists
    ]
    return df


def build_text_quality_story_summary(
    df: pd.DataFrame,
    group_col: str = 'conversation_id',
    story_exclusion_min_flagged_rows: int = 2,
    exclude_if_first_human_flagged: bool = True,
    count_slots: bool = False,
) -> pd.DataFrame:
    """
    Summarize deterministic text-quality QC at story level.

    count_slots controls what the exclusion threshold counts. The default
    (False) counts flagged ROWS, which is right for the human experiments: a
    row carries at most one or two human contributions and the flag is about
    that respondent's input.

    Simulated conditions pass True, so the threshold counts flagged SLOTS. Both
    slots of an AI-AI turn are model output, so a turn where both sides came
    back empty is two lost contributions, not one, and counting it once would
    let a story that lost a whole exchange sit under the threshold.
    """
    if group_col not in df.columns:
        raise ValueError(f"Expected '{group_col}' column in DataFrame")
    if 'text_qc_flagged' not in df.columns:
        raise ValueError("Expected 'text_qc_flagged' column in DataFrame")

    agg = {
        'n_rows': (group_col, 'size'),
        'n_text_qc_flagged': ('text_qc_flagged', 'sum'),
        'starter': ('starter', 'first'),
    }
    for optional_col in [
        'respondent_id', 'respondent_id_u1', 'respondent_id_u2',
        'source_conversation_id', 'condition',
    ]:
        if optional_col in df.columns:
            agg[optional_col] = (optional_col, 'first')

    summary = df.groupby(group_col, dropna=False).agg(**agg).reset_index()

    first_human_flagged = pd.Series(False, index=summary.index)
    if exclude_if_first_human_flagged and {'starter', 'turn', 'author_1_text_qc_flagged'}.issubset(df.columns):
        first_human_stories = set(
            df[
                df['starter'].eq('author_1')
                & df['turn'].eq(1)
                & df['author_1_text_qc_flagged']
            ][group_col]
        )
        first_human_flagged = summary[group_col].isin(first_human_stories)

    summary['exclude_first_human_qc_flagged'] = first_human_flagged

    if count_slots:
        slot_flag_columns = [
            column for column in df.columns
            if column.endswith('_text_qc_flagged') and column != 'text_qc_flagged'
        ]
        per_story_slots = df.groupby(group_col, dropna=False)[slot_flag_columns].sum().sum(axis=1)
        summary['n_text_qc_flagged_slots'] = (
            summary[group_col].map(per_story_slots).fillna(0).astype(int)
        )
        n_flagged = summary['n_text_qc_flagged_slots']
    else:
        n_flagged = summary['n_text_qc_flagged']

    summary['exclude_for_text_qc'] = (
        n_flagged.ge(story_exclusion_min_flagged_rows)
        | summary['exclude_first_human_qc_flagged']
    )
    return summary


def filter_by_text_quality_story_qc(
    df: pd.DataFrame,
    story_summary: pd.DataFrame,
    group_col: str = 'conversation_id',
) -> pd.DataFrame:
    """Remove full stories marked for exclusion by text-quality QC summary."""
    if group_col not in df.columns:
        raise ValueError(f"Expected '{group_col}' column in DataFrame")
    if group_col not in story_summary.columns or 'exclude_for_text_qc' not in story_summary.columns:
        raise ValueError("Story summary must include conversation IDs and exclude_for_text_qc")

    n_before = len(df)
    excluded_ids = set(story_summary.loc[story_summary['exclude_for_text_qc'], group_col])
    filtered = df[~df[group_col].isin(excluded_ids)].copy()
    n_after = len(filtered)
    n_removed = n_before - n_after
    print("Text-quality story filtering:")
    print(f"  Excluding: {len(excluded_ids)} conversation(s)")
    print(f"  Before: {n_before} rows")
    print(f"  After: {n_after} rows")
    print(f"  Removed: {n_removed} rows ({100*n_removed/max(n_before, 1):.1f}%)")
    return filtered


def drop_text_qc_flagged_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    Drop turn-level rows where text-quality QC has flagged any author slot.

    Used as a row-level outlier filter (alternative to story-level exclusion).
    Requires the `text_qc_flagged` column produced by `add_text_quality_qc`.
    """
    if "text_qc_flagged" not in df.columns:
        return df.copy()
    n_before = len(df)
    out = df[~df["text_qc_flagged"].fillna(False).astype(bool)].copy()
    n_after = len(out)
    print(
        f"Row-level QC filtering: dropped {n_before - n_after} flagged row(s) "
        f"({100*(n_before - n_after)/max(n_before, 1):.1f}%)"
    )
    return out
