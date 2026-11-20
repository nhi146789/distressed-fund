"""Recovery waterfall: who gets paid, in what order, out of what value.

Simplified US Chapter 11, written so it can be tested line by line:

1. Admin and DIP costs come off the top.
2. Secured claims are paid in rank order, but only up to the collateral value.
   Any shortfall on a secured claim becomes a deficiency claim (it turns unsecured).
3. Unsecured claims (including deficiencies) share what is left of the value, pro rata.
   Subordinated claims only get paid once all senior unsecured claims are paid in full.
4. Equity gets whatever is left after every claim is paid in full.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from credit.instruments import CapitalStructure


@dataclass
class Claim:
    name: str
    rank: int
    amount: float
    secured: bool
    subordinated: bool = False


def waterfall(enterprise_value: float, cash: float, claims: list[Claim], admin_costs: float = 0.0,
              secured_collateral_share: float = 0.92) -> pd.DataFrame:
    """Distribute value. `secured_collateral_share` is the part of value the secured lenders' liens cover.

    Returns one row per claim plus an 'Equity' row. Columns: claim, rank, amount, paid, recovery_pct, note.
    """
    available = max(0.0, enterprise_value + cash - admin_costs)
    collateral = available * secured_collateral_share
    rows = []

    # Step 1: secured claims, by rank, out of collateral value
    deficiency = {}
    rem_coll = collateral
    paid = {}
    for c in sorted([c for c in claims if c.secured], key=lambda c: c.rank):
        p = min(c.amount, rem_coll)
        rem_coll -= p
        paid[c.name] = p
        deficiency[c.name] = c.amount - p

    # Step 2: everything left (unused collateral + non-collateral value) goes to the unsecured pool
    pool_value = available - sum(paid.values())
    unsec = [(c.name, c.amount, c.subordinated, c.rank) for c in claims if not c.secured]
    unsec += [(f"{n} (deficiency)", d, False, 0) for n, d in deficiency.items() if d > 1e-9]
    senior = [u for u in unsec if not u[2]]
    junior = [u for u in unsec if u[2]]

    senior_total = sum(u[1] for u in senior)
    senior_paid = min(pool_value, senior_total)
    for name, amt, _, _ in senior:
        paid[name] = senior_paid * amt / senior_total if senior_total > 0 else 0.0
    left = pool_value - senior_paid

    junior_total = sum(u[1] for u in junior)
    junior_paid = min(left, junior_total)
    for name, amt, _, _ in junior:
        paid[name] = junior_paid * amt / junior_total if junior_total > 0 else 0.0
    equity = left - junior_paid

    # Fold the deficiency recoveries back into the secured claim they came from
    out = []
    for c in sorted(claims, key=lambda c: c.rank):
        got = paid.get(c.name, 0.0) + paid.get(f"{c.name} (deficiency)", 0.0)
        note = ""
        if c.secured and deficiency.get(c.name, 0) > 1e-9:
            note = "deficiency claim joins unsecured pool"
        out.append({"claim": c.name, "rank": c.rank, "amount": c.amount, "paid": got,
                    "recovery_pct": 100 * got / c.amount if c.amount else 0.0, "note": note})
    df = pd.DataFrame(out)
    df["fulcrum"] = False
    impaired = df[df["recovery_pct"] < 99.95]
    if not impaired.empty:
        df.loc[impaired["rank"].idxmin(), "fulcrum"] = True   # most senior impaired claim
    df.loc[len(df)] = {"claim": "Equity", "rank": 99, "amount": 0.0, "paid": equity,
                       "recovery_pct": 0.0, "note": "residual value", "fulcrum": False}
    return df


# --------------------------------------------------------------------------- benchmarks
# Long-run recoveries by seniority, discounted ultimate (S&P LossStats). These are the
# anchor a screen is read against: a price far below where its seniority has historically
# landed is either an opportunity or a warning, and deciding which is the job. Kept here
# rather than in the interface because two screens now quote them and they must agree.
# See CLAUDE.md section 7; do not change without a source.
LONG_RUN_RECOVERY = {
    1: 83,      # ABL revolver
    2: 75,      # First lien term loan
    3: 75,      # First lien notes
    4: 52,      # Second lien
    5: 49,      # Senior unsecured
    6: 32,      # Subordinated
}

# First lien recoveries have fallen from the high 70s to this band: cov-lite, loan-only
# structures with thin cushions, and liability management layering (S&P; Moody's, 2025).
RECENT_FIRST_LIEN = (55, 61)


def long_run_recovery(rank: int) -> int:
    """What this seniority has historically recovered, as a percentage of claim."""
    return LONG_RUN_RECOVERY.get(rank, 49)
