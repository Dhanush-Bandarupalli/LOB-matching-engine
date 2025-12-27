# lob-matching-engine

Deterministic limit order book for limit orders with price-time priority and FIFO queues per price level.

## Invariants
- Price-time priority: asks sorted ascending, bids sorted descending, FIFO within each price level.
- Maker price determines execution price.
- Unique order IDs; cancellations remove only resting quantity.
- Integer prices and quantities only; timestamps are non-negative and preserve arrival order.

## Integer pricing rationale
All prices are stored as integers to avoid floating point rounding, ensure deterministic comparisons, and keep ordering stable across platforms.

## Commands
Run these from the repository root:

```
pip install -e .
pytest
python benches/bench_matching.py
```
