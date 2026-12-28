"""Wallet adapters. Rehnuma never holds money: it only asks her wallet to move money, and she approves with her PIN.

DemoWallet keeps a pretend ledger for pilots and demos. A real partner (for example a licensed mobile wallet)
plugs in by implementing the same methods; see PartnerWallet for the contract.
"""
from __future__ import annotations

from dataclasses import dataclass

from .db import DB


@dataclass
class Result:
    status: str          # "approved" | "pending" | "failed"
    ref: str = ""
    message: str = ""


class DemoWallet:
    name = "demo"
    demo = True

    def __init__(self, db: DB):
        self.db = db

    def link(self, uid: str) -> Result:
        self.db.link_wallet(uid, self.name, "demo-" + uid[:8])
        return Result("approved", "demo-" + uid[:8])

    def is_linked(self, uid: str) -> bool:
        return self.db.wallet_link(uid) is not None

    def save(self, uid: str, amount: int, note: str = "") -> Result:
        self.db.ledger_add(uid, "save", amount, note)
        return Result("approved")

    def topup(self, uid: str, amount: int, note: str = "") -> Result:
        self.db.ledger_add(uid, "topup", amount, note)
        return Result("approved")

    def spend(self, uid: str, amount: int, note: str = "") -> Result:
        if amount > self.balance(uid):
            return Result("failed", message="not enough")
        self.db.ledger_add(uid, "spend", amount, note)
        return Result("approved")

    def balance(self, uid: str) -> int:
        return self.db.ledger_balance(uid)

    def history(self, uid: str, n: int = 8) -> list[dict]:
        return self.db.ledger(uid, n)


class PartnerWallet:
    """Contract for a real wallet partner. Every method must:
    - send a payment or link request that she approves inside the partner's app with her PIN;
    - return Result("pending") until the partner confirms, then the partner's callback marks it approved;
    - never let Rehnuma hold, pool or lend money.
    Implement once a partnership agreement and API access are in place.
    """
    name = "partner"
    demo = False

    def __init__(self, db: DB):
        raise NotImplementedError("No wallet partner is connected yet. Use REHNUMA_WALLET=demo.")


def make_wallet(name: str, db: DB):
    if name == "demo":
        return DemoWallet(db)
    if name == "partner":
        return PartnerWallet(db)
    raise ValueError(f"Unknown REHNUMA_WALLET '{name}'. Use 'demo'.")
