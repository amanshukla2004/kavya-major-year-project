# GRDH-ED: Reversible Data Hiding in the Encrypted Domain

Local, VS Code-ready implementation of the scheme from *"A General Framework
for RDH-ED with Multiple Data Hiders Based on Secret Sharing and Hamming
Code"* (Li, Fu, Gao, Yu — IEEE TCSVT 2026).

Refactored from a Kaggle notebook into a plain Python package. No GPU, no
notebook magics, no `/kaggle/input/...` paths — everything runs from the
command line or from VS Code's Python/Jupyter tooling.

## What changed vs. the Kaggle notebook

- `%%writefile` cells → real files under `grdhed/` (`gf256.py`, `hamming74.py`, `core.py`, `formulas.py`).
- `!pip install nistrng` → moved to `requirements.txt` (commented out, optional) and split into its own script (`nist_check.py`) so the core demo has no network dependency at all.
- Kaggle `IMAGE_PATH = "/kaggle/input/..."` → `--image` CLI argument pointing at any local file path.
- Inline `plt.show()` (which needs a Kaggle/Jupyter display) → plots are saved to `outputs/*.png` by default (`matplotlib.use("Agg")`), so it works in a plain terminal. If you're running inside VS Code's interactive window, you can just as easily call the functions there and use `plt.show()` normally.
- Fixed one line-ordering artifact introduced by the source PDF's OCR extraction in `extract_group` (the `p = 7 - err_pos` assignment).

## Setup

```bash
git clone <this-folder-or-repo>
cd grdhed_project
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Running in VS Code

1. Open this folder in VS Code (`code .`).
2. Select the `.venv` interpreter via the Command Palette → "Python: Select Interpreter".
3. Run `demo.py` directly (Run ▶ button, or `F5` with the default Python launch config), or from the integrated terminal:

   ```bash
   python demo.py
   ```

4. To step through it interactively, either:
   - Use VS Code's **Jupyter extension** to run `demo.py` cell-by-cell (VS Code recognizes `# %%` markers — add them if you want cell boundaries), or
   - Open a `.ipynb` in VS Code and `from grdhed import full_pipeline, full_reconstruct` — all the logic lives in the importable package, not notebook cells, so it works identically in a script or a notebook.

## Usage

```bash
# Synthetic 128x128 test image, default (k,n) = (5,6)
python demo.py

# Your own image
python demo.py --image path/to/image.png --k 5 --n 6

# Different threshold
python demo.py --k 4 --n 6

# Skip plot generation (fastest / CI-friendly)
python demo.py --no-plots
```

Output plots (when not using `--no-plots`) are written to `outputs/`:
- `outputs/reconstruction.png` — original vs. recovered image vs. diff
- `outputs/share_histograms.png` — per-share byte histograms (uniformity check)

## Tests

```bash
pytest
```

Runs GF(2⁸) arithmetic checks, Hamming code single-bit-correction checks,
and an end-to-end lossless-recovery check across every possible k-of-n
share subset for a small test image. Also runnable from VS Code's Testing
panel once `pytest` is installed in the selected interpreter.

## Optional: NIST randomness check

Needs an extra dependency and, on first run, downloads it from PyPI:

```bash
pip install nistrng
python nist_check.py
```

## Honesty note on fidelity

The source PDF's figures (bit-layout diagrams, exact G/H Hamming matrices)
were partially garbled by PDF→text OCR extraction. Rather than guess at
corrupted numbers, this code uses a standard, textbook-correct (7,4)
Hamming code and a self-consistent bit-packing scheme that reproduces the
paper's actual mechanism (Algorithms 1–4, Theorems 1–3) — verified
end-to-end to be fully lossless for every k-of-n share subset. Numeric
worked examples won't match the paper's Figs. 5–8 digit-for-digit (a
different but equally-valid Hamming code choice), but the algorithm, its
guarantees, and its capacity formulas are faithfully reproduced.
