"""
RQ1 condition-level semantic-space map (2D cosine UMAP with 68% spread ellipses
and condition centroids) on precomputed full-story QZhou embeddings.

Install dependencies once if needed:
    pip install pyarrow umap-learn matplotlib numpy pandas
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
import numpy as np
import pandas as pd
import umap


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT_PATH = Path(__file__).resolve().parent / "gemini_umap_conditions.png"
CONDITIONS = ["HH", "HA", "AH", "AA-same", "AA-cross"]


def add_cov_ellipse(ax, x, y, color, n_std=1.0, alpha=0.10):
    """Draw a 1-SD (~68% in 2D) covariance ellipse around a condition's points."""
    cov = np.cov(x, y)
    vals, vecs = np.linalg.eigh(cov)
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]
    theta = np.degrees(np.arctan2(*vecs[:, 0][::-1]))
    width, height = 2 * n_std * np.sqrt(vals)
    ell = Ellipse(
        xy=(np.mean(x), np.mean(y)),
        width=width,
        height=height,
        angle=theta,
        facecolor=color,
        edgecolor=color,
        alpha=alpha,
        linewidth=1.2,
    )
    ax.add_patch(ell)


def main():
    meta = pd.read_parquet(DATA / "processed" / "stories.parquet")
    meta = meta[meta["cond"].isin(CONDITIONS)].copy()

    emb_df = pd.read_parquet(DATA / "processed" / "embeddings" / "gemini_story.parquet")
    merged = meta[["story_id", "cond", "story_model"]].merge(emb_df, on="story_id", how="inner")

    emb_cols = [c for c in emb_df.columns if c.startswith("e")]
    embeddings = merged[emb_cols].to_numpy(dtype=np.float32)
    embeddings /= np.linalg.norm(embeddings, axis=1, keepdims=True)

    coords = umap.UMAP(
        n_neighbors=15,
        min_dist=0.1,
        n_components=2,
        metric="cosine",
        random_state=42,
    ).fit_transform(embeddings)

    merged["UMAP1"] = coords[:, 0]
    merged["UMAP2"] = coords[:, 1]

    colors = plt.get_cmap("Set1").colors
    fig, ax = plt.subplots(figsize=(8, 6))

    for cond, color in zip(CONDITIONS, colors):
        sub = merged[merged["cond"] == cond]
        add_cov_ellipse(ax, sub["UMAP1"], sub["UMAP2"], color=color, n_std=1.5, alpha=0.10)
        ax.scatter(
            sub["UMAP1"],
            sub["UMAP2"],
            color=color,
            label=f"{cond} (n={len(sub)})",
            alpha=0.70,
            s=28,
        )
        ax.scatter(
            sub["UMAP1"].mean(),
            sub["UMAP2"].mean(),
            color=color,
            marker="D",
            s=110,
            edgecolor="black",
            linewidth=1.2,
            zorder=5,
        )

    ax.set_title("Gemini-001 Story Embeddings (UMAP) by Condition")
    ax.set_xlabel("UMAP 1")
    ax.set_ylabel("UMAP 2")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT_PATH, dpi=200)
    print(f"Saved condition map to {OUT_PATH}")


if __name__ == "__main__":
    main()
