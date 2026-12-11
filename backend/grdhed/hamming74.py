"""
Standard systematic (7,4) Hamming code.

We use a self-consistent systematic construction G=[I4|P], H=[P^T|I3]
(the source paper's own figures were degraded by PDF->text OCR extraction,
so exact bit values can't be reliably recovered from the source; this is a
standard, textbook-correct (7,4) Hamming code with the SAME properties the
paper relies on: 16 codewords, minimum distance 3, single-bit error
correction).

Codewords/bytes here are all in [0, 127] (7-bit values stored in a byte).

---
AI SUMMARY:
This module implements the systematic (7,4) Hamming code error correction 
used by the algorithm to separate the image data and the embedded secret data 
upon reconstruction.
---
"""

P = [
    [1, 1, 0],
    [1, 0, 1],
    [0, 1, 1],
    [1, 1, 1],
]

# G = [I4 | P]  (4x7)
G = [[1 if i == j else 0 for j in range(4)] + P[i] for i in range(4)]

# H = [P^T | I3]  (3x7)
PT = [[P[r][c] for r in range(4)] for c in range(3)]
H = [PT[i] + [1 if j == i else 0 for j in range(3)] for i in range(3)]


def _bits_to_int(bits):
    v = 0
    for b in bits:
        v = (v << 1) | b
    return v


def _int_to_bits(v, n):
    return [(v >> (n - 1 - i)) & 1 for i in range(n)]


def encode4(data4):
    """data4: list of 4 bits -> 7-bit codeword (int 0..127)."""
    cw = []
    for col in range(7):
        b = 0
        for row in range(4):
            b ^= data4[row] & G[row][col]
        cw.append(b)
    return _bits_to_int(cw)


ALL_CODEWORDS = sorted(encode4(_int_to_bits(d, 4)) for d in range(16))
_CW_SET = set(ALL_CODEWORDS)


def is_codeword(v: int) -> bool:
    return (v & 0x7F) in _CW_SET


def syndrome(cw7: int):
    bits = _int_to_bits(cw7 & 0x7F, 7)
    s = [0, 0, 0]
    for row in range(3):
        b = 0
        for col in range(7):
            b ^= H[row][col] & bits[col]
        s[row] = b
    return s


# Map each nonzero syndrome -> which bit position (0=MSB..6=LSB) it flags.
_SYN_TO_POS = {}
for pos in range(7):
    _bits = [0] * 7
    _bits[pos] = 1
    _s = tuple(syndrome(_bits_to_int(_bits)))
    if _s != (0, 0, 0):
        _SYN_TO_POS[_s] = pos


def correct(cw7: int):
    """Return (corrected_codeword, error_bit_pos or None)."""
    v = cw7 & 0x7F
    s = tuple(syndrome(v))
    if s == (0, 0, 0):
        return v, None
    pos = _SYN_TO_POS.get(s)
    if pos is None:
        # shouldn't happen for single-bit errors with this H
        return v, None
    corrected = v ^ (1 << (6 - pos))
    return corrected, pos


def nearest_codeword(value: int):
    """Find the (7,4) Hamming codeword with minimum |decimal distance|
    to `value` (0..127), as used in Algorithm 2 of the paper."""
    best = min(ALL_CODEWORDS, key=lambda c: abs(c - value))
    return best


def _self_test():
    assert len(ALL_CODEWORDS) == 16, ALL_CODEWORDS
    # Min Hamming distance should be 3 -> single bit errors always correctable.
    for cw in ALL_CODEWORDS:
        for pos in range(7):
            flipped = cw ^ (1 << (6 - pos))
            corrected, epos = correct(flipped)
            assert corrected == cw, (cw, pos, flipped, corrected)
    assert nearest_codeword(ALL_CODEWORDS[0]) == ALL_CODEWORDS[0]
    print("hamming74.py self-test PASSED.")
    print("Codewords:", ALL_CODEWORDS)


if __name__ == "__main__":
    _self_test()
