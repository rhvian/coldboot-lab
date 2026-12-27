"""Simple transaction ledger parser with 2 intentional bugs for agent benchmark."""
from __future__ import annotations
import csv
from pathlib import Path


def parse_amount(raw: str) -> float:
    """Parse strings like '¥1,234.50', '-$42.00', ' 100 ' into float."""
    s = raw.strip().replace(",", "")
    # BUG 1: strips currency symbol BEFORE checking leading '-' sign, so '-$42.00' fails
    for sym in ("¥", "$", "€", "RMB", "USD"):
        s = s.replace(sym, "")
    return round(float(s), 2)


def summarize_csv(path: Path) -> dict[str, float]:
    """Sum amounts per category, ignoring empty/comment lines and zeroing missing categories."""
    totals: dict[str, float] = {}
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cat = (row.get("category") or "").strip().lower()
            amt_raw = (row.get("amount") or "").strip()
            if not cat or not amt_raw:
                continue
            # BUG 2: overwrites instead of accumulating!
            totals[cat] = parse_amount(amt_raw)
    return {k: round(v, 2) for k, v in totals.items()}
