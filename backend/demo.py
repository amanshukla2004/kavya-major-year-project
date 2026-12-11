"""
GRDH-ED demo — local / VS Code version.

Run from the project root, e.g.:

    python demo.py
    python demo.py --image path/to/your/image.png --k 5 --n 6
    python demo.py --no-plots            # headless / CI mode, no matplotlib windows

Everything here is pure NumPy/Python (no GPU dependency), so it runs on
any local machine or VS Code's Python environment without modification.

---
AI SUMMARY:
This file serves as the main entry point to visually demonstrate the 
Reversible Data Hiding algorithm. It handles loading a cover image, embedding 
a secret message across multiple generated shares, and testing the 
reconstruction process for accuracy.
---
"""

import argparse
import itertools
import math

import numpy as np

from grdhed import full_pipeline, full_reconstruct
from grdhed.formulas import grdhed_formulas, modified_grdhed_formulas


def make_synthetic_image(size=128, seed=0) -> np.ndarray:
    """Structured test image (stand-in for e.g. the paper's Baboon/Jetplane/
    Map/Cameraman test images) — used when no --image path is given."""
    xg = np.linspace(-3, 3, size)
    xx, yy = np.meshgrid(xg, xg)
    rng_img = np.random.default_rng(seed)
    base = np.sin(xx * 2) * np.cos(yy * 1.5) * 80 + 128
    noise = rng_img.normal(0, 15, (size, size))
    return np.clip(base + noise, 0, 255).astype(np.uint8)


def load_image(path: str) -> np.ndarray:
    from PIL import Image

    return np.array(Image.open(path).convert("L"))


def run_demo(image_path, k, n, seed, show_plots):
    if image_path:
        cover_img = load_image(image_path)
        print(f"Loaded image: {image_path} shape={cover_img.shape}")
    else:
        cover_img = make_synthetic_image()
        print(f"Using synthetic test image, shape={cover_img.shape}")

    secret_message = (
        "Patient record 88213: reimbursement approved. "
        "Amount: 4520.75 USD. Diagnosis code A-19. "
    ) * 6
    secret_bits = "".join(f"{ord(c):08b}" for c in secret_message)

    state = full_pipeline(cover_img, secret_bits, k=k, n=n, seed=seed)
    print(
        f"threshold (k,n) = ({k},{n}) | {state['n_groups']} coefficient groups "
        f"| secret payload used: {len(secret_message)} chars"
    )

    # Reconstruct with an arbitrary k-of-n subset (drop share index 2, if present)
    which = [i for i in range(n) if i != min(2, n - 1)][:k]
    rec_img, rec_s3 = full_reconstruct(state, k, cover_img.shape, which_shares=which)

    img_lossless = np.array_equal(rec_img, cover_img)
    rec_bits = "".join(f"{v:03b}" for v in rec_s3)[: len(secret_bits)]
    secret_lossless = rec_bits == secret_bits

    mse = np.mean((rec_img.astype(float) - cover_img.astype(float)) ** 2)
    psnr = float("inf") if mse == 0 else 10 * np.log10(255**2 / mse)

    print(f"\nReconstructed from shares {which}")
    print(f"  Image lossless  : {img_lossless}  (MSE={mse:.6f}, PSNR={psnr})")
    print(f"  Secret lossless : {secret_lossless}")

    rec_bytes = [rec_bits[i : i + 8] for i in range(0, len(rec_bits), 8)]
    rec_text = "".join(chr(int(b, 2)) for b in rec_bytes if len(b) == 8)
    print(f"  Recovered secret text (first 120 chars): {rec_text[:120]!r}")

    # -----------------------------------------------------------------
    # Fault-tolerance verification: every possible k-of-n subset
    # -----------------------------------------------------------------
    print(f"\nVerifying all C({n},{k}) possible {k}-of-{n} subsets...")
    results = []
    for subset in itertools.combinations(range(n), k):
        rec_img_s, rec_s3_s = full_reconstruct(state, k, cover_img.shape, which_shares=list(subset))
        ok_img = np.array_equal(rec_img_s, cover_img)
        bits_s = "".join(f"{v:03b}" for v in rec_s3_s)[: len(secret_bits)]
        ok_sec = bits_s == secret_bits
        results.append((subset, ok_img, ok_sec))
        print(f"  shares={subset} image_lossless={ok_img} secret_lossless={ok_sec}")
    all_ok = all(r[1] and r[2] for r in results)
    print(f"\nAll {len(results)} possible {k}-of-{n} subsets fully lossless: {all_ok}")

    # -----------------------------------------------------------------
    # Formulas (Table III / IV)
    # -----------------------------------------------------------------
    print("\nData expansion / embedding rate formulas:")
    for kk in sorted({2, 3, 4, k, n}):
        if kk < 1 or kk > n:
            continue
        print("  GRDH-ED         ", grdhed_formulas(kk, n))
        print("  Modified GRDH-ED", modified_grdhed_formulas(kk, n))

    if show_plots:
        _make_plots(cover_img, rec_img, state, n)

    return {
        "cover_img": cover_img,
        "rec_img": rec_img,
        "state": state,
        "img_lossless": img_lossless,
        "secret_lossless": secret_lossless,
        "all_subsets_ok": all_ok,
    }


def _make_plots(cover_img, rec_img, state, n):
    import matplotlib

    matplotlib.use("Agg")  # safe default for headless/local runs; swap to a GUI backend if you want live windows
    import matplotlib.pyplot as plt
    import os

    os.makedirs("outputs", exist_ok=True)

    # Original / recovered / diff
    fig, ax = plt.subplots(1, 3, figsize=(10, 4))
    ax[0].imshow(cover_img, cmap="gray")
    ax[0].set_title("Original")
    ax[0].axis("off")
    ax[1].imshow(rec_img, cmap="gray")
    ax[1].set_title("Recovered")
    ax[1].axis("off")
    diff = np.abs(rec_img.astype(int) - cover_img.astype(int))
    ax[2].imshow(diff, cmap="hot", vmin=0, vmax=1)
    ax[2].set_title(f"|diff| (max={diff.max()})")
    ax[2].axis("off")
    plt.tight_layout()
    fig.savefig("outputs/reconstruction.png", dpi=150)
    plt.close(fig)

    # Share histograms
    def shares_matrix(share_lists):
        return [np.array(s, dtype=np.uint8) for s in share_lists]

    cshare_arrs = shares_matrix(state["cshares"])
    dshare_arrs = shares_matrix(state["dshares"])
    mshare_arrs = shares_matrix(state["mshares"])

    fig, axes = plt.subplots(3, n, figsize=(3 * n, 7), sharex=True, sharey=False)
    titles = ["CShare (image)", "DShare (secret)", "MShare (marked)"]
    for row, (arrs, title) in enumerate(zip([cshare_arrs, dshare_arrs, mshare_arrs], titles)):
        for i in range(n):
            axis = axes[row, i]
            axis.hist(arrs[i], bins=32, range=(0, 255), color=["#e07a9b", "#2a9d8f", "#8d7ae0"][row])
            if row == 0:
                axis.set_title(f"Share {i + 1}")
            if i == 0:
                axis.set_ylabel(title, fontsize=9)
    plt.tight_layout()
    fig.savefig("outputs/share_histograms.png", dpi=150)
    plt.close(fig)

    print("\nSaved plots to outputs/reconstruction.png and outputs/share_histograms.png")


def main():
    parser = argparse.ArgumentParser(description="GRDH-ED local demo")
    parser.add_argument("--image", type=str, default=None, help="Path to a grayscale image (any local path). Defaults to a synthetic test image.")
    parser.add_argument("--k", type=int, default=5, help="Reconstruction threshold k")
    parser.add_argument("--n", type=int, default=6, help="Total number of shares n")
    parser.add_argument("--seed", type=int, default=7, help="RNG seed")
    parser.add_argument("--no-plots", action="store_true", help="Skip matplotlib plot generation")
    args = parser.parse_args()

    run_demo(args.image, args.k, args.n, args.seed, show_plots=not args.no_plots)


if __name__ == "__main__":
    main()
