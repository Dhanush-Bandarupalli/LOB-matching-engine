from __future__ import annotations

from bisect import bisect_left
from collections import deque
from typing import Deque, Dict, List, Optional

from .types import Order, Side, Trade


class OrderBook:
    def __init__(self) -> None:
        self.bids: Dict[int, Deque[Order]] = {}
        self.asks: Dict[int, Deque[Order]] = {}
        self.bid_prices: List[int] = []
        self.ask_prices: List[int] = []
        self.order_index: Dict[str, tuple[Side, int, int]] = {}
        self.seen_order_ids: set[str] = set()

    def add(self, order: Order) -> list[Trade]:
        self._validate_order(order)
        if order.order_id in self.seen_order_ids or order.order_id in self.order_index:
            raise ValueError("duplicate order id")

        trades: list[Trade] = []
        qty_remaining = order.qty

        if order.side is Side.BUY:
            qty_remaining = self._execute_buy(order, qty_remaining, trades)
            if qty_remaining > 0:
                self._rest_order(order, qty_remaining, is_bid=True)
        else:
            qty_remaining = self._execute_sell(order, qty_remaining, trades)
            if qty_remaining > 0:
                self._rest_order(order, qty_remaining, is_bid=False)

        self.seen_order_ids.add(order.order_id)
        return trades

    def cancel(self, order_id: str) -> bool:
        info = self.order_index.get(order_id)
        if info is None:
            return False

        side, price, idx = info
        book = self.bids if side is Side.BUY else self.asks
        level = book.get(price)
        if level is None or idx < 0 or idx >= len(level):
            raise ValueError("order index inconsistent")

        self._remove_at_index(level, idx)
        self._remove_index(order_id)

        if level:
            self._reindex_level(level, side, price)
        else:
            del book[price]
            if side is Side.BUY:
                self._remove_price(self.bid_prices, price)
            else:
                self._remove_price(self.ask_prices, price)
        return True

    def best_bid(self) -> Optional[int]:
        return self.bid_prices[-1] if self.bid_prices else None

    def best_ask(self) -> Optional[int]:
        return self.ask_prices[0] if self.ask_prices else None

    def spread(self) -> Optional[int]:
        best_bid = self.best_bid()
        best_ask = self.best_ask()
        if best_bid is None or best_ask is None:
            return None
        return best_ask - best_bid

    def depth(self) -> dict[str, int]:
        bid_qty = sum(order.qty for level in self.bids.values() for order in level)
        ask_qty = sum(order.qty for level in self.asks.values() for order in level)
        return {"bids": bid_qty, "asks": ask_qty}

    def _execute_buy(self, order: Order, qty_remaining: int, trades: list[Trade]) -> int:
        while qty_remaining > 0:
            best_ask = self.best_ask()
            if best_ask is None or best_ask > order.price:
                break

            level = self.asks[best_ask]
            if not level:
                raise ValueError("empty ask level")

            maker = level[0]
            traded_qty = min(qty_remaining, maker.qty)
            trades.append(
                Trade(
                    taker_order_id=order.order_id,
                    maker_order_id=maker.order_id,
                    price=maker.price,
                    qty=traded_qty,
                )
            )
            qty_remaining -= traded_qty
            maker.qty -= traded_qty

            if maker.qty == 0:
                level.popleft()
                self._remove_index(maker.order_id)
                if level:
                    self._reindex_level(level, Side.SELL, best_ask)
                else:
                    del self.asks[best_ask]
                    self._remove_price(self.ask_prices, best_ask)
        return qty_remaining

    def _execute_sell(self, order: Order, qty_remaining: int, trades: list[Trade]) -> int:
        while qty_remaining > 0:
            best_bid = self.best_bid()
            if best_bid is None or best_bid < order.price:
                break

            level = self.bids[best_bid]
            if not level:
                raise ValueError("empty bid level")

            maker = level[0]
            traded_qty = min(qty_remaining, maker.qty)
            trades.append(
                Trade(
                    taker_order_id=order.order_id,
                    maker_order_id=maker.order_id,
                    price=maker.price,
                    qty=traded_qty,
                )
            )
            qty_remaining -= traded_qty
            maker.qty -= traded_qty

            if maker.qty == 0:
                level.popleft()
                self._remove_index(maker.order_id)
                if level:
                    self._reindex_level(level, Side.BUY, best_bid)
                else:
                    del self.bids[best_bid]
                    self._remove_price(self.bid_prices, best_bid)
        return qty_remaining

    def _rest_order(self, order: Order, qty_remaining: int, is_bid: bool) -> None:
        resting = Order(
            order_id=order.order_id,
            side=order.side,
            price=order.price,
            qty=qty_remaining,
            ts=order.ts,
        )

        book = self.bids if is_bid else self.asks
        prices = self.bid_prices if is_bid else self.ask_prices

        level = book.get(resting.price)
        if level is None:
            level = deque()
            book[resting.price] = level
            self._insert_price(prices, resting.price)

        level.append(resting)
        self.order_index[resting.order_id] = (resting.side, resting.price, len(level) - 1)

    def _reindex_level(self, level: Deque[Order], side: Side, price: int) -> None:
        for idx, resting_order in enumerate(level):
            self.order_index[resting_order.order_id] = (side, price, idx)

    def _remove_index(self, order_id: str) -> None:
        self.order_index.pop(order_id, None)

    def _insert_price(self, prices: List[int], price: int) -> None:
        pos = bisect_left(prices, price)
        if pos == len(prices) or prices[pos] != price:
            prices.insert(pos, price)

    def _remove_price(self, prices: List[int], price: int) -> None:
        pos = bisect_left(prices, price)
        if pos == len(prices) or prices[pos] != price:
            raise ValueError("price level missing")
        prices.pop(pos)

    def _remove_at_index(self, level: Deque[Order], idx: int) -> None:
        level.rotate(-idx)
        level.popleft()
        level.rotate(idx)

    def _validate_order(self, order: Order) -> None:
        if not isinstance(order, Order):
            raise ValueError("order must be Order")
        if not order.order_id or not isinstance(order.order_id, str):
            raise ValueError("order_id must be non-empty str")
        if not isinstance(order.side, Side):
            raise ValueError("side must be Side")
        if not isinstance(order.price, int) or order.price <= 0:
            raise ValueError("price must be positive int")
        if not isinstance(order.qty, int) or order.qty <= 0:
            raise ValueError("qty must be positive int")
        if not isinstance(order.ts, int) or order.ts < 0:
            raise ValueError("ts must be non-negative int")
