"""
AI SUMMARY:
This is the automated test suite for verifying the mathematical correctness 
of the underlying cryptographic primitives (GF256 arithmetic, Hamming code) 
as well as the full end-to-end pipeline (lossless recovery).
"""
import itertools
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from grdhed import gf256, hamming74, full_pipeline, full_reconstruct


def test_gf256_arithmetic():
    assert gf256.gf_add(200, 200) == 0
    for a, b in [(37, 91), (200, 3), (1, 254)]:
        assert gf256.gf_div(gf256.gf_mult(a, b), b) == a


def test_gf256_interpolation_roundtrip():
    import random

    random.seed(0)
    k = 5
    coeffs = [random.randint(0, 255) for _ in range(k)]
    xs = list(range(1, k + 1))
    ys = [gf256.poly_eval(coeffs, x) for x in xs]
    recovered = gf256.lagrange_interpolate_coeffs(xs, ys)
    assert recovered == coeffs


def test_hamming74_single_bit_correction():
    assert len(hamming74.ALL_CODEWORDS) == 16
    for cw in hamming74.ALL_CODEWORDS:
        for pos in range(7):
            flipped = cw ^ (1 << (6 - pos))
            corrected, _ = hamming74.correct(flipped)
            assert corrected == cw


def test_full_pipeline_lossless_small_image():
    rng = np.random.default_rng(0)
    cover_img = rng.integers(0, 256, size=(16, 16), dtype=np.uint8)
    secret_message = "hello world, this is a secret payload!"
    secret_bits = "".join(f"{ord(c):08b}" for c in secret_message)

    k, n = 5, 6
    state = full_pipeline(cover_img, secret_bits, k=k, n=n, seed=1)

    for subset in itertools.combinations(range(n), k):
        rec_img, rec_s3 = full_reconstruct(state, k, cover_img.shape, which_shares=list(subset))
        assert np.array_equal(rec_img, cover_img)
        rec_bits = "".join(f"{v:03b}" for v in rec_s3)[: len(secret_bits)]
        assert rec_bits == secret_bits
