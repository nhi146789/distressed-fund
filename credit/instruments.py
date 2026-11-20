"""Debt instruments and capital structures.

Seniority rank: 1 is paid first. The revolver and the term loan share the first lien.
"""
from __future__ import annotations

from dataclasses import dataclass, field

SENIORITY_LABEL = {
    1: "Revolver (1L)",
    2: "Term Loan B (1L)",
    3: "Senior Secured Notes",
    4: "Senior Unsecured Notes",
    5: "Subordinated Notes",
}


@dataclass
class Debt:
    id: str
    issuer: str
    kind: str               # revolver | term_loan | secured_notes | unsecured_notes | sub_notes
    rank: int               # 1..5
    secured: bool
    original: float         # $M originally issued (or revolver commitment)
    balance: float          # $M outstanding now
    spread: float           # fixed coupon for notes; spread over base rate for floating debt
    floating: bool
    maturity_month: int     # months from the simulation start
    amort_pct: float = 0.0  # annual scheduled amortization, % of original
    pik: bool = False       # interest accrues to principal instead of paying cash
    past_due: float = 0.0   # principal that was due at maturity and not paid

    @property
    def label(self) -> str:
        return SENIORITY_LABEL[self.rank]

    def coupon(self, base_rate: float) -> float:
        return self.spread + (base_rate if self.floating else 0.0)


@dataclass
class CapitalStructure:
    company_id: str
    instruments: list[Debt] = field(default_factory=list)

    def by_rank(self) -> list[Debt]:
        return sorted(self.instruments, key=lambda d: d.rank)

    @property
    def revolver(self) -> Debt | None:
        return next((d for d in self.instruments if d.kind == "revolver"), None)

    def total_debt(self) -> float:
        return sum(d.balance for d in self.instruments)

    def secured_debt(self) -> float:
        return sum(d.balance for d in self.instruments if d.secured)

    def revolver_availability(self) -> float:
        r = self.revolver
        return max(0.0, r.original - r.balance) if r else 0.0
