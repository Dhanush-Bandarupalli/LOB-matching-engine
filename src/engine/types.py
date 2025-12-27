from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass(slots=True)
class Order:
    order_id: str
    side: Side
    price: int
    qty: int
    ts: int


@dataclass(slots=True)
class Trade:
    taker_order_id: str
    maker_order_id: str
    price: int
    qty: int
