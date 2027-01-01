"""Fountain: proof-of-contribution measure for OSUN.qchein / PAKET.

A contribution from any medium (physical, mental, digital) becomes a
verified receipt ("drop"). Weight grows with diminishing returns per
subject; a matching pool amplifies many small contributors quadratically.
No personal data: only fact hashes.
"""
import hashlib, math
from dataclasses import dataclass, field

MEDIA = ("physical", "mental", "digital")

@dataclass
class Drop:
    subject: str          # public identifier / sign, not personal data
    medium: str
    amount: float         # normalised contribution (capacity value)
    proof: str            # test run / PoC / witness / onchain reference
    verified: bool = False

    def fact_hash(self) -> str:
        raw = f"{self.subject}|{self.medium}|{self.amount}|{self.proof}"
        return hashlib.sha256(raw.encode()).hexdigest()

@dataclass
class Fountain:
    cap_per_subject: float = 1000.0   # per period
    drops: list = field(default_factory=list)

    def add(self, drop: Drop) -> bool:
        if drop.medium not in MEDIA or drop.amount <= 0 or not drop.verified:
            return False
        total = sum(d.amount for d in self.drops if d.subject == drop.subject)
        if total + drop.amount > self.cap_per_subject:
            return False
        self.drops.append(drop)
        return True

    def weight(self, subject: str) -> float:
        """Diminishing returns: sqrt of verified contribution."""
        total = sum(d.amount for d in self.drops if d.subject == subject)
        return math.sqrt(total)

    def matching(self, pool: float) -> dict:
        """Quadratic matching: pool split by squared sum of roots.

        Many small contributors outweigh one large: weight uses
        (sum of sqrt(amount_i))^2 per subject group share.
        """
        subjects = sorted({d.subject for d in self.drops})
        scores = {}
        for s in subjects:
            roots = sum(math.sqrt(d.amount) for d in self.drops if d.subject == s)
            scores[s] = roots ** 2
        total = sum(scores.values())
        if total == 0:
            return {}
        return {s: pool * scores[s] / total for s in subjects}

    def surplus_share(self, surplus: float, reserve_rate: float = 0.05) -> dict:
        """Distribute surplus after the reserve, by contribution weight."""
        distributable = surplus * (1 - reserve_rate)
        subjects = sorted({d.subject for d in self.drops})
        weights = {s: self.weight(s) for s in subjects}
        total = sum(weights.values())
        if total == 0:
            return {}
        return {s: distributable * weights[s] / total for s in subjects}
