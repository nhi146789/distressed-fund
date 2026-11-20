"""Append-only event log. Nothing is ever edited or deleted, only added.

Every interesting thing that happens (covenant breach, revolver draw, health state
change, maturity) is one row. That is how you can click on a company later and see
why it ended up where it did.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass
class EventLog:
    rows: list[dict[str, Any]] = field(default_factory=list)

    def add(self, month: int, company_id: str, kind: str, detail: str, severity: int = 1, **data: Any) -> None:
        self.rows.append({"seq": len(self.rows), "month": month, "company_id": company_id,
                          "kind": kind, "severity": severity, "detail": detail, **data})

    def to_frame(self) -> pd.DataFrame:
        cols = ["seq", "month", "company_id", "kind", "severity", "detail"]
        if not self.rows:
            return pd.DataFrame(columns=cols)
        return pd.DataFrame(self.rows)[cols]
