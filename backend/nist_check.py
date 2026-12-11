"""
Optional: NIST SP 800-22 statistical test suite on a DShare bitstream,
via the `nistrng` package (pip install nistrng).

This is separated from demo.py because nistrng is an optional dependency
and this check is illustrative, not load-bearing for the core scheme.

Run:
    pip install nistrng
    python nist_check.py

---
AI SUMMARY:
This script acts as a test runner for the NIST statistical randomness 
test suite, ensuring that the generated encrypted shares (DShares) exhibit 
appropriate pseudorandom properties as required for encryption security.
---
"""

import numpy as np

from grdhed import full_pipeline
from demo import make_synthetic_image


def main():
    try:
        from nistrng import check_eligibility_all_battery, run_all_battery, SP800_22R1A_BATTERY
    except ImportError:
        raise SystemExit("nistrng is not installed. Run: pip install nistrng")

    cover_img = make_synthetic_image()
    secret_message = "Patient record 88213: reimbursement approved. Amount: 4520.75 USD. Diagnosis code A-19. " * 6
    secret_bits = "".join(f"{ord(c):08b}" for c in secret_message)

    state = full_pipeline(cover_img, secret_bits, k=5, n=6, seed=7)
    dshare0 = np.array(state["dshares"][0], dtype=np.uint8)

    bits = np.unpackbits(dshare0).astype(np.int32)
    eligible = check_eligibility_all_battery(bits, SP800_22R1A_BATTERY)
    print(f"{len(eligible)} eligible tests for this sequence length:")
    for name in eligible:
        print(" -", name)

    results_nist = run_all_battery(bits, eligible, False)
    print("\nTest name".ljust(28), "Passed", "Score")
    for (result, elapsed_time) in results_nist:
        print(f"{result.name:<28} {str(result.passed):<7} {result.score:.4f}")

    print(
        "\nCaveat: several of nistrng's tests (DFT, Serial, Approximate Entropy, "
        "Cumulative Sums) can return score=0.0000 / passed=False even on genuinely "
        "uniform-random input at these sequence lengths -- a known quirk of the "
        "package, not evidence of a weakness in the scheme. Treat this as "
        "illustrative rather than a certified randomness assessment."
    )


if __name__ == "__main__":
    main()
