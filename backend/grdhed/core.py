"""
Implementation of the GRDH-ED scheme (basic variant) from:
"A General Framework for Reversible Data Hiding in the Encrypted Domain
with Multiple Data Hiders Based on Secret Sharing and Hamming Code"
(Li, Fu, Gao, Yu -- IEEE TCSVT 2026)

This follows Algorithms 1-4 of the paper. Where the source PDF's figures
were too garbled by OCR extraction to recover exact bit layouts, a
self-consistent equivalent is used and clearly commented (see the
hamming74.py docstring). The embedding/extraction mechanism (Theorem 1 & 3:
single-bit Hamming correction simultaneously separates image data and
secret data) is reproduced faithfully.

---
AI SUMMARY:
This file contains the core cryptographic and image manipulation logic for the 
GRDH-ED algorithm. It defines the pipeline for preprocessing image pixels, 
generating Shamir's Secret Shares for both the image and the secret data, 
embedding the data, and performing the reverse extraction process to recover 
lossless images and hidden text.
---
"""

import math
import random

import numpy as np

from . import gf256
from . import hamming74 as hc

# ---------------------------------------------------------------------------
# Algorithm 1: Image preprocessing (8-bit pixels -> 7-bit preprocessed pixels)
# ---------------------------------------------------------------------------


def preprocess_image(pixels_8bit: np.ndarray):
    """Flatten 8-bit pixel values, repack as 7-bit values (0..127)."""
    flat = pixels_8bit.flatten().astype(np.uint8)
    bits = np.unpackbits(flat)  # MSB-first bits, length = 8*N
    n_bits = len(bits)
    pad = (-n_bits) % 7
    if pad:
        rng = np.random.default_rng(1234)
        bits = np.concatenate([bits, rng.integers(0, 2, size=pad, dtype=np.uint8)])
    bits = bits.reshape(-1, 7)
    weights = 1 << np.arange(6, -1, -1)
    cp = (bits * weights).sum(axis=1).astype(np.int64)
    return cp, pad


def rebuild_image(cp: np.ndarray, pad: int, out_shape):
    """Inverse of preprocess_image: 7-bit values -> original 8-bit pixels."""
    bits = np.zeros((len(cp), 7), dtype=np.uint8)
    for i in range(7):
        bits[:, i] = (cp >> (6 - i)) & 1
    flat_bits = bits.flatten()
    if pad:
        flat_bits = flat_bits[:-pad]
    flat_bits = flat_bits[: (len(flat_bits) // 8) * 8]
    bytes_ = np.packbits(flat_bits)
    return bytes_.reshape(out_shape)


# ---------------------------------------------------------------------------
# Difference / identification-bit packing (Fig. 4 mechanism)
# ---------------------------------------------------------------------------


def _pack_plan(num, k_minus_num):
    """
    Deterministic plan mapping `num` pixel-difference nibbles into
    `k_minus_num` coefficient slots, matching the paper's Fig. 4 pattern:
      - if num == k_minus_num (k even): 1 pixel per coefficient
        (high nibble = B,d ; low nibble = random)
      - if num == k_minus_num + 1 (k odd): the FIRST slot packs 2 pixels
        (both nibbles real, no random -- and the matching secret
        coefficient is forced to 0 so nothing overwrites it), all
        remaining slots hold 1 pixel each (+random low nibble)
    Returns a list of ('pair', i, i+1) or ('single', i) per slot, in order.
    """
    plan = []
    if num == k_minus_num:
        for i in range(num):
            plan.append(("single", i))
    elif num == k_minus_num + 1:
        plan.append(("pair", 0, 1))
        for i in range(2, num):
            plan.append(("single", i))
    else:
        raise ValueError(f"unexpected num/k-num relationship: {num} vs {k_minus_num}")
    return plan


# ---------------------------------------------------------------------------
# Algorithm 2: Image sharing
# ---------------------------------------------------------------------------


def image_share_group(cp_group, k, n, xs, rng):
    """
    cp_group: list of `num` consecutive preprocessed pixel values (0..127)
    Returns: (shares list of length n, side_info) where side_info is used
    only for inspection/debugging (the honest receiver recovers everything
    from >=k shares alone, without needing this side info).
    """
    num = math.ceil(k / 2)
    assert len(cp_group) == num
    k_minus_num = k - num
    plan = _pack_plan(num, k_minus_num)

    coeffs = [0] * k
    bd = []  # (B_t, d_t) per pixel, for reference
    for t, cp in enumerate(cp_group):
        cw = hc.nearest_codeword(cp)
        d = abs(cp - cw)
        assert d <= 7, "difference exceeds 3-bit budget (shouldn't happen for (7,4) code)"
        B = 1 if cp >= cw else 0
        coeffs[t] = cw
        bd.append((B, d))

    for slot_idx, item in enumerate(plan):
        s = num + slot_idx
        if item[0] == "pair":
            _, i, j = item
            nib_i = (bd[i][0] << 3) | bd[i][1]
            nib_j = (bd[j][0] << 3) | bd[j][1]
            coeffs[s] = (nib_i << 4) | nib_j
        else:
            _, i = item
            nib_i = (bd[i][0] << 3) | bd[i][1]
            r4 = rng.randint(0, 15)
            coeffs[s] = (nib_i << 4) | r4

    shares = [gf256.poly_eval(coeffs, x) for x in xs]
    return shares, {"coeffs": coeffs, "plan": plan, "bd": bd, "codewords": coeffs[:num]}


# ---------------------------------------------------------------------------
# Algorithm 3: Secret data sharing
# ---------------------------------------------------------------------------


def secret_share_group(secret3_group, k, n, xs, rng):
    """
    secret3_group: list of `num` 3-bit ints (0..7), num = ceil(k/2)
    """
    num = math.ceil(k / 2)
    assert len(secret3_group) == num
    k_minus_num = k - num

    coeffs = [0] * k
    for t, s3 in enumerate(secret3_group):
        coeffs[t] = 0 if s3 == 0 else (1 << (s3 - 1))  # a_t = 2^(p-1), p = s3

    k_odd = k % 2 == 1
    for j in range(k_minus_num):
        s = num + j
        if k_odd and j == 0:
            coeffs[s] = 0  # forced zero: protects the paired (B,d) slot
        else:
            coeffs[s] = rng.randint(1, 15)

    shares = [gf256.poly_eval(coeffs, x) for x in xs]
    return shares, {"coeffs": coeffs}


# ---------------------------------------------------------------------------
# Data embedding (eq. 4): MShare = CShare XOR DShare (GF(2^8) addition)
# ---------------------------------------------------------------------------


def embed(cshares, dshares):
    return [gf256.gf_add(c, d) for c, d in zip(cshares, dshares)]


# ---------------------------------------------------------------------------
# Algorithm 4: Data extraction & image recovery
# ---------------------------------------------------------------------------


def extract_group(mshares_subset, xs_subset, k, num):
    """
    mshares_subset / xs_subset: exactly k marked shares + their x-coords.
    Returns (recovered_cp_values, recovered_secret3_values).
    """
    coeffs = gf256.lagrange_interpolate_coeffs(xs_subset, mshares_subset)

    recovered_cp = [None] * num
    recovered_s3 = [None] * num

    # --- first `num` coefficients: Hamming-protected ---
    for t in range(num):
        c = coeffs[t] & 0x7F
        corrected, err_pos = hc.correct(c)
        if err_pos is None:
            recovered_s3[t] = 0
            hc_val = corrected
        else:
            # hc.correct()'s err_pos is MSB-first (0=bit weight 64 ... 6=bit weight 1);
            # embedding used a'_t = 1 << (s3-1), i.e. LSB-first weight (s3-1).
            # weight = 6 - err_pos => s3 = weight + 1 = 7 - err_pos
            p = 7 - err_pos
            recovered_s3[t] = p
            hc_val = corrected
        recovered_cp[t] = hc_val

    # --- remaining k-num coefficients: (B,d) nibble(s) + secret randomness ---
    k_minus_num = k - num
    plan = _pack_plan(num, k_minus_num)
    for slot_idx, item in enumerate(plan):
        s = num + slot_idx
        c = coeffs[s] & 0xFF
        if item[0] == "pair":
            _, i, j = item
            nib_i = (c >> 4) & 0xF
            nib_j = c & 0xF
            for idx, nib in ((i, nib_i), (j, nib_j)):
                B = (nib >> 3) & 1
                d = nib & 0x7
                recovered_cp[idx] = recovered_cp[idx] + d if B == 1 else recovered_cp[idx] - d
        else:
            _, i = item
            nib_i = (c >> 4) & 0xF  # high nibble survives (secret's part is low-nibble only)
            B = (nib_i >> 3) & 1
            d = nib_i & 0x7
            recovered_cp[i] = recovered_cp[i] + d if B == 1 else recovered_cp[i] - d

    return recovered_cp, recovered_s3


# ---------------------------------------------------------------------------
# End-to-end driver
# ---------------------------------------------------------------------------


def full_pipeline(cover_pixels: np.ndarray, secret_bits: str, k: int, n: int, seed=42):
    rng = random.Random(seed)
    xs = list(range(1, n + 1))

    cp, pad = preprocess_image(cover_pixels)
    num = math.ceil(k / 2)

    # pad cp to a multiple of `num`
    extra = (-len(cp)) % num
    if extra:
        cp = np.concatenate([cp, np.zeros(extra, dtype=cp.dtype)])
    n_pixels = len(cp)
    n_groups = n_pixels // num

    # secret data -> 3-bit groups, enough to cover all pixel groups
    needed_bits = n_groups * num * 3
    sbits = (secret_bits * (needed_bits // len(secret_bits) + 1))[:needed_bits]
    secret3 = [int(sbits[i : i + 3], 2) for i in range(0, needed_bits, 3)]

    cshares_all = [[] for _ in range(n)]
    dshares_all = [[] for _ in range(n)]
    for g in range(n_groups):
        cp_group = cp[g * num : (g + 1) * num].tolist()
        s3_group = secret3[g * num : (g + 1) * num]
        cshares, _ = image_share_group(cp_group, k, n, xs, rng)
        dshares, _ = secret_share_group(s3_group, k, n, xs, rng)
        for i in range(n):
            cshares_all[i].append(cshares[i])
            dshares_all[i].append(dshares[i])

    mshares_all = [embed(cshares_all[i], dshares_all[i]) for i in range(n)]

    return {
        "cp": cp,
        "pad": pad,
        "num": num,
        "n_groups": n_groups,
        "cshares": cshares_all,
        "dshares": dshares_all,
        "mshares": mshares_all,
        "xs": xs,
        "secret3": secret3,
        "n_pixels": n_pixels,
    }


def full_reconstruct(state, k, out_shape, which_shares=None):
    xs = state["xs"]
    n = len(xs)
    mshares_all = state["mshares"]
    num = state["num"]
    n_groups = state["n_groups"]

    if which_shares is None:
        which_shares = list(range(k))  # first k of n
    xs_subset = [xs[i] for i in which_shares]

    recovered_cp = np.zeros(state["n_pixels"], dtype=np.int64)
    recovered_secret3 = []
    for g in range(n_groups):
        mshares_subset = [mshares_all[i][g] for i in which_shares]
        cp_vals, s3_vals = extract_group(mshares_subset, xs_subset, k, num)
        recovered_cp[g * num : (g + 1) * num] = cp_vals
        recovered_secret3.extend(s3_vals)

    img = rebuild_image(recovered_cp, state["pad"], out_shape)
    return img, recovered_secret3
