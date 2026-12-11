"""
GF(2^8) arithmetic using the primitive polynomial specified in the paper:
    g(x) = x^8 + x^4 + x^3 + x^2 + 1   (=> reduction byte 0x1D, full poly 0x11D)

Addition in GF(2^8) is bitwise XOR (used everywhere as "+").
Multiplication uses the standard shift-and-reduce algorithm.
Log/antilog tables are built for fast multiply/inverse and for
Lagrange interpolation (needed for polynomial reconstruction).

---
AI SUMMARY:
This module provides Galois Field (GF(2^8)) mathematical operations 
required for Shamir's Secret Sharing scheme, including addition, 
multiplication, division, and Lagrange interpolation.
---
"""

POLY = 0x11D  # x^8 + x^4 + x^3 + x^2 + 1
REDUCE_BYTE = POLY & 0xFF  # 0x1D


def gf_add(a: int, b: int) -> int:
    """Addition (and subtraction) in GF(2^8) is XOR."""
    return (a ^ b) & 0xFF


def gf_mult_slow(a: int, b: int) -> int:
    """Reference (unoptimized) multiply via shift-and-reduce."""
    p = 0
    a &= 0xFF
    b &= 0xFF
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= REDUCE_BYTE
        b >>= 1
    return p & 0xFF


def _find_generator() -> int:
    """Find a generator (primitive element) of GF(2^8) for this polynomial."""
    for g in range(2, 256):
        seen = set()
        x = 1
        for _ in range(255):
            x = gf_mult_slow(x, g)
            if x in seen:
                break
            seen.add(x)
        if len(seen) == 255:
            return g
    raise RuntimeError("no generator found (bad polynomial?)")


_GEN = _find_generator()

LOG = [0] * 256
ALOG = [0] * 256
_x = 1
for _i in range(255):
    ALOG[_i] = _x
    LOG[_x] = _i
    _x = gf_mult_slow(_x, _GEN)
ALOG[255] = ALOG[0]


def gf_mult(a: int, b: int) -> int:
    a &= 0xFF
    b &= 0xFF
    if a == 0 or b == 0:
        return 0
    return ALOG[(LOG[a] + LOG[b]) % 255]


def gf_pow(a: int, e: int) -> int:
    a &= 0xFF
    if e == 0:
        return 1
    if a == 0:
        return 0
    return ALOG[(LOG[a] * e) % 255]


def gf_inv(a: int) -> int:
    a &= 0xFF
    if a == 0:
        raise ZeroDivisionError("no inverse for 0 in GF(2^8)")
    return ALOG[(255 - LOG[a]) % 255]


def gf_div(a: int, b: int) -> int:
    return gf_mult(a, gf_inv(b))


def poly_eval(coeffs, x: int) -> int:
    """Evaluate f(x) = coeffs[0] + coeffs[1]*x + ... over GF(2^8)."""
    result = 0
    xp = 1
    for c in coeffs:
        result ^= gf_mult(c, xp)
        xp = gf_mult(xp, x)
    return result


def lagrange_interpolate_coeffs(xs, ys):
    """
    Given k points (xs[i], ys[i]) on a degree (k-1) polynomial over GF(2^8),
    recover all k coefficients a_0..a_{k-1} (eq. 5 in the paper).
    Solved via a GF(2^8) Vandermonde linear system (Gauss-Jordan elimination).
    """
    k = len(xs)
    # Build augmented matrix [V | y]
    M = [[gf_pow(xs[i], j) for j in range(k)] + [ys[i]] for i in range(k)]
    for col in range(k):
        piv = None
        for r in range(col, k):
            if M[r][col] != 0:
                piv = r
                break
        if piv is None:
            raise ValueError("singular system (duplicate x values?)")
        M[col], M[piv] = M[piv], M[col]
        inv = gf_inv(M[col][col])
        M[col] = [gf_mult(v, inv) for v in M[col]]
        for r in range(k):
            if r != col and M[r][col] != 0:
                factor = M[r][col]
                M[r] = [gf_add(M[r][c], gf_mult(factor, M[col][c])) for c in range(k + 1)]
    return [M[i][k] for i in range(k)]


def _self_test():
    import random
    random.seed(0)
    assert gf_add(200, 200) == 0
    for _ in range(200):
        a, b = random.randint(0, 255), random.randint(1, 255)
        assert gf_div(gf_mult(a, b), b) == a
    k = 5
    coeffs = [random.randint(0, 255) for _ in range(k)]
    xs = list(range(1, k + 1))
    ys = [poly_eval(coeffs, x) for x in xs]
    recovered = lagrange_interpolate_coeffs(xs, ys)
    assert recovered == coeffs, (recovered, coeffs)
    print("gf256.py self-test PASSED. Generator element:", _GEN)


if __name__ == "__main__":
    _self_test()
