"""
Data expansion & embedding rate formulas (Table III / IV of the paper).
Closed-form calculators, not simulation results.

---
AI SUMMARY:
This module contains mathematical formulas to calculate the theoretical 
data expansion and embedding rates based on threshold values (k, n) 
as defined in the original research paper.
---
"""

import math


def grdhed_formulas(k, n):
    num = math.ceil(k / 2)
    image_owner_expansion = n * 8 / (7 * num)
    data_hider_expansion = 8 / (7 * num)
    er_o = 24 / 7  # bits per original-image pixel (constant, per the paper)
    er_e = 3 * num / k  # bits per encrypted-image pixel
    return dict(
        threshold=(k, n),
        num=num,
        image_owner_expansion=image_owner_expansion,
        data_hider_expansion=data_hider_expansion,
        ER_o=er_o,
        ER_e=er_e,
    )


def modified_grdhed_formulas(k, n):
    if k % 2 == 0:
        er_o = 48 / 7
        er_e = 3.0
    else:
        er_o = 48 * (k - 1) / (7 * (k + 1))
        er_e = 3 * (k - 1) / k
    return dict(threshold=(k, n), ER_o=er_o, ER_e=er_e)
