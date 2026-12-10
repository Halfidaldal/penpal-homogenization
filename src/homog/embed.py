"""Text embeddings and the wide parquet layout of data/processed/embeddings.

QZhou (VM homog3/s03_embed.py, lang/v4/gpu_v4.py qzhou): Kingsoft-LLM/QZhou-Embedding, bfloat16, batch 1, left
padding, no instruction, unit-normalised; whole texts, no chunking. Needs transformers 4.51.1: under transformers 5
every pair of texts comes out at cosine ~.99, so encode_qzhou aborts if the mean pairwise cosine is above .95.
CISR (VM lang/style_embed.py, lang/v4/gpu_v4.py style): AnnaWegmann/Style-Embedding; each text split into 150-word
chunks, chunks embedded and unit-normalised, their sum normalised again (chunk-and-pool).
Glyph normalisation (Brain: 2026-11-24 CISR typography check, level L1): about half of CISR's writer signal is how
punctuation is typed, so CISR embeds normalised text. Curly quotes become straight ones, every dash becomes " - ",
"..." replaces the ellipsis character, whitespace is collapsed. Punctuation choices are kept, glyphs removed.
"""
import re
import numpy as np

_GLYPHS = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u2032": "'",
                         "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"', "\u2033": '"',
                         "\u00ab": '"', "\u00bb": '"', "\u2026": "..."})
_DASH = re.compile(r"\s*(?:[\u2012\u2013\u2014\u2015\u2212]|--+|(?<=\s)-(?=\s))\s*")


def normalise_glyphs(t):
    """L1 glyph normalisation (see module docstring). A hyphen inside a word (well-known) is not a dash."""
    t = _DASH.sub(" - ", t.translate(_GLYPHS))
    return re.sub(r"\s+", " ", t).strip()


def encode_qzhou(texts):
    import torch
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer("Kingsoft-LLM/QZhou-Embedding", device="cuda", trust_remote_code=True,
                            tokenizer_kwargs={"padding_side": "left"}, model_kwargs={"torch_dtype": torch.bfloat16})
    E = np.asarray(m.encode(list(texts), batch_size=1, normalize_embeddings=True, show_progress_bar=True), np.float32)
    s = E[np.random.default_rng(0).choice(len(E), min(300, len(E)), replace=False)]
    mc = float((s @ s.T)[np.triu_indices(len(s), 1)].mean())
    print(f"QZhou: {E.shape}, mean pairwise cosine {mc:.3f}", flush=True)
    if mc > .95:
        raise SystemExit("degenerate QZhou embeddings: check that transformers is 4.51.1")
    return E


def encode_chunked(texts, model_id="AnnaWegmann/Style-Embedding", words=150):
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(model_id, device="cuda")
    chunks, owner = [], []
    for i, t in enumerate(texts):
        w = t.split()
        for a in range(0, max(len(w), 1), words):
            chunks.append(" ".join(w[a:a + words])); owner.append(i)
    C = m.encode(chunks, batch_size=128, normalize_embeddings=True, show_progress_bar=True)
    E = np.zeros((len(texts), C.shape[1]), np.float32)
    np.add.at(E, np.array(owner), C)
    return E / np.linalg.norm(E, axis=1, keepdims=True)


def encode_unique(texts, encoder):
    """Encode each distinct text once; returns one row per input text."""
    import pandas as pd
    u = pd.Series(list(texts)).drop_duplicates().tolist(); ix = {t: i for i, t in enumerate(u)}
    E = encoder(u)
    return E[[ix[t] for t in texts]]


def save_wide(keys, E, path):
    """keys: DataFrame of key columns (one row per vector); written as key columns + e0001 ... (float32)."""
    import pyarrow as pa, pyarrow.parquet as pq
    cols = {c: pa.array(keys[c].to_numpy()) for c in keys.columns}
    cols.update({f"e{i + 1:04d}": pa.array(np.ascontiguousarray(E[:, i]), pa.float32()) for i in range(E.shape[1])})
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table(cols), path)
    print(f"{path.name}: {E.shape}", flush=True)
