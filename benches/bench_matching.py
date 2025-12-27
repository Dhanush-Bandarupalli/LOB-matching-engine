from __future__ import annotations

from time import perf_counter

from engine import Order, OrderBook, Side


def main() -> None:
    book = OrderBook()
    base_price = 100
    ask_count = 2000
    ask_qty = 100
    for i in range(ask_count):
        book.add(
            Order(
                order_id=f"ask-{i}",
                side=Side.SELL,
                price=base_price + i,
                qty=ask_qty,
                ts=i,
            )
        )

    total_orders = 50_000
    start = perf_counter()
    for i in range(total_orders):
        book.add(
            Order(
                order_id=f"buy-{i}",
                side=Side.BUY,
                price=base_price + ask_count,
                qty=1,
                ts=ask_count + i,
            )
        )
    elapsed = perf_counter() - start
    rate = total_orders / elapsed if elapsed > 0 else 0.0

    print(f"total orders: {total_orders}")
    print(f"elapsed seconds: {elapsed:.6f}")
    print(f"orders per second: {rate:.2f}")


if __name__ == "__main__":
    main()
