"""Gemini embeddings (content, taskType=SEMANTIC_SIMILARITY) via Google AI Studio API.

Embeds every unique text in data/interim/units/{story_texts,windows}.parquet using
gemini-embedding-001 (3072 dims, unit-normalised) and writes:
  data/processed/embeddings/gemini_story.parquet
  data/processed/embeddings/gemini_window.parquet

Works with pyarrow if installed, or falls back to R's `arrow` package to read/write Parquet.
Usage: python3 scripts/02b_gemini_embeddings.py [--workers 6] [--batch-size 100]
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

import numpy as np
import requests


ROOT = Path(__file__).resolve().parents[1]
UNITS_DIR = ROOT / "data" / "interim" / "units"
OUT_DIR = ROOT / "data" / "processed" / "embeddings"
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:batchEmbedContents"


def load_api_key() -> str:
    """Load GEMINI_API_KEY (or GOOGLE_API_KEY) from environment or repo .env."""
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        if os.environ.get(name):
            return os.environ[name]
    env_path = ROOT / ".env"
    if env_path.exists():
        for ln in env_path.read_text().splitlines():
            if "=" in ln and not ln.strip().startswith("#"):
                k, v = ln.split("=", 1)
                if k.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
                    return v.strip().strip('"').strip("'")
    raise RuntimeError("GEMINI_API_KEY not found in environment or .env")


def read_unit_table(parquet_path: Path, key_col: str, text_col: str = "text"):
    """Read (key_list, text_list) from a Parquet file via pyarrow or R arrow."""
    try:
        import pyarrow.parquet as pq  # type: ignore

        tbl = pq.read_table(parquet_path, columns=[key_col, text_col])
        return tbl[key_col].to_pylist(), tbl[text_col].to_pylist()
    except ImportError:
        with tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False) as tf:
            tmp_path = Path(tf.name)
        r_code = (
            f'library(arrow); library(jsonlite); '
            f'd <- read_parquet("{parquet_path}", col_select = c("{key_col}", "{text_col}")); '
            f'stream_out(d, file("{tmp_path}"), verbose = FALSE)'
        )
        subprocess.run(["Rscript", "-e", r_code], check=True)
        keys, texts = [], []
        with tmp_path.open() as fh:
            for line in fh:
                rec = json.loads(line)
                keys.append(rec[key_col])
                texts.append(rec.get(text_col, "") or "")
        tmp_path.unlink(missing_ok=True)
        return keys, texts


def save_wide_parquet(key_col: str, keys: list, emb: np.ndarray, out_path: Path) -> None:
    """Write key_col + e0001..e3072 (float32) Parquet matching data/processed/embeddings layout."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    emb = np.ascontiguousarray(emb, dtype=np.float32)
    try:
        import pyarrow as pa  # type: ignore
        import pyarrow.parquet as pq  # type: ignore

        cols = {key_col: pa.array(keys)}
        for i in range(emb.shape[1]):
            cols[f"e{i + 1:04d}"] = pa.array(np.ascontiguousarray(emb[:, i]), pa.float32())
        pq.write_table(pa.table(cols), out_path)
    except ImportError:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            keys_csv = td_path / "keys.csv"
            bin_path = td_path / "emb.bin"
            # Write keys CSV
            with keys_csv.open("w") as fh:
                fh.write(f"{key_col}\n")
                for k in keys:
                    fh.write(f'"{k}"\n')
            # tofile() always writes C-order (row-major), so R must read with byrow = TRUE
            np.ascontiguousarray(emb, dtype=np.float32).tofile(bin_path)
            n_rows, n_dims = emb.shape
            r_code = f"""
            suppressMessages(library(arrow))
            keys <- read.csv("{keys_csv}", stringsAsFactors = FALSE)[["{key_col}"]]
            con <- file("{bin_path}", "rb")
            vals <- readBin(con, what = "numeric", n = {n_rows * n_dims}L, size = 4L)
            close(con)
            mat <- matrix(vals, nrow = {n_rows}L, ncol = {n_dims}L, byrow = TRUE)
            cols <- list()
            cols[["{key_col}"]] <- Array$create(keys)
            for (j in seq_len({n_dims}L)) {{
              cols[[sprintf("e%04d", j)]] <- Array$create(mat[, j], type = float32())
            }}
            tbl <- do.call(arrow_table, cols)
            write_parquet(tbl, "{out_path}")
            """
            subprocess.run(["Rscript", "-e", r_code], check=True)
    print(f"Saved {out_path.name}: {emb.shape}", flush=True)


def embed_batch(batch_idx: int, texts: list, api_key: str, max_retries: int = 8):
    """Call batchEmbedContents for up to 100 texts with exponential backoff on 429/5xx."""
    payload = {
        "requests": [
            {
                "model": "models/gemini-embedding-001",
                "content": {"parts": [{"text": t if t else " "}]},
                "taskType": "SEMANTIC_SIMILARITY",
            }
            for t in texts
        ]
    }
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    delay = 1.0
    for attempt in range(max_retries):
        try:
            r = requests.post(API_URL, headers=headers, json=payload, timeout=60)
            if r.status_code == 200:
                embs = [item["values"] for item in r.json()["embeddings"]]
                arr = np.asarray(embs, dtype=np.float32)
                norms = np.linalg.norm(arr, axis=1, keepdims=True)
                arr /= np.maximum(norms, 1e-12)
                return batch_idx, arr
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(delay)
                delay = min(delay * 2.0, 30.0)
                continue
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
        except requests.RequestException:
            if attempt == max_retries - 1:
                raise
            time.sleep(delay)
            delay = min(delay * 2.0, 30.0)
    raise RuntimeError(f"Batch {batch_idx} failed after {max_retries} retries")


def encode_unique_gemini(texts: list, api_key: str, batch_size: int = 100, workers: int = 6) -> np.ndarray:
    """Deduplicate texts, embed via batchEmbedContents in parallel, and map back."""
    unique_texts = []
    text_to_idx = {}
    for t in texts:
        if t not in text_to_idx:
            text_to_idx[t] = len(unique_texts)
            unique_texts.append(t)

    batches = [unique_texts[i:i + batch_size] for i in range(0, len(unique_texts), batch_size)]
    print(f"Embedding {len(unique_texts)} unique texts in {len(batches)} batches (workers={workers})...", flush=True)

    results = [None] * len(batches)
    t0 = time.time()
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(embed_batch, bi, b, api_key) for bi, b in enumerate(batches)]
        for fut in as_completed(futs):
            bi, arr = fut.result()
            results[bi] = arr
            done += 1
            if done % 25 == 0 or done == len(batches):
                elapsed = time.time() - t0
                print(f"  {done}/{len(batches)} batches done ({elapsed:.1f}s)", flush=True)

    unique_emb = np.vstack(results)
    # Sanity check mean pairwise cosine on a 300-row sample
    rng = np.random.default_rng(0)
    samp = unique_emb[rng.choice(len(unique_emb), min(300, len(unique_emb)), replace=False)]
    mc = float((samp @ samp.T)[np.triu_indices(len(samp), 1)].mean())
    print(f"Gemini embeddings: {unique_emb.shape}, sample mean pairwise cosine = {mc:.3f}", flush=True)

    idx_map = np.array([text_to_idx[t] for t in texts], dtype=np.int64)
    return unique_emb[idx_map]


def main():
    parser = argparse.ArgumentParser(description="Generate gemini-embedding-001 embeddings.")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument(
        "--parts",
        nargs="+",
        default=["story", "window", "seat"],
        choices=["story", "window", "seat"],
        help="Which unit tables to embed (default: story window seat)",
    )
    args = parser.parse_args()

    api_key = load_api_key()

    specs = {
        "story":  (UNITS_DIR / "story_texts.parquet", "story_id",  OUT_DIR / "gemini_story.parquet"),
        "window": (UNITS_DIR / "windows.parquet",     "window_id", OUT_DIR / "gemini_window.parquet"),
        "seat":   (UNITS_DIR / "seats.parquet",       "unit_id",   OUT_DIR / "gemini_seat.parquet"),
    }

    loaded = []
    all_texts = []
    for part in args.parts:
        in_path, key_col, out_path = specs[part]
        keys, texts = read_unit_table(in_path, key_col)
        loaded.append((key_col, keys, len(keys), out_path))
        all_texts.extend(texts)

    all_emb = encode_unique_gemini(all_texts, api_key, batch_size=args.batch_size, workers=args.workers)

    offset = 0
    for key_col, keys, n_rows, out_path in loaded:
        save_wide_parquet(key_col, keys, all_emb[offset:offset + n_rows], out_path)
        offset += n_rows


if __name__ == "__main__":
    main()
