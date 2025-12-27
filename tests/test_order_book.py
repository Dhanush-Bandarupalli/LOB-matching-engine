import pytest

from engine import Order, OrderBook, Side


def test_simple_match():
    book = OrderBook()
    book.add(Order(order_id="ask-1", side=Side.SELL, price=100, qty=5, ts=1))

    trades = book.add(Order(order_id="buy-1", side=Side.BUY, price=100, qty=5, ts=2))

    assert len(trades) == 1
    trade = trades[0]
    assert trade.price == 100
    assert trade.qty == 5
    assert trade.taker_order_id == "buy-1"
    assert trade.maker_order_id == "ask-1"
    assert book.best_bid() is None
    assert book.best_ask() is None
    assert book.depth() == {"bids": 0, "asks": 0}


def test_partial_fill_and_resting():
    book = OrderBook()
    book.add(Order(order_id="ask-1", side=Side.SELL, price=100, qty=10, ts=1))

    trades = book.add(Order(order_id="buy-1", side=Side.BUY, price=100, qty=6, ts=2))
    assert len(trades) == 1
    trade = trades[0]
    assert trade.qty == 6
    assert trade.price == 100
    assert book.best_ask() == 100
    assert book.depth()["asks"] == 4

    trades_second = book.add(Order(order_id="buy-2", side=Side.BUY, price=100, qty=4, ts=3))
    assert len(trades_second) == 1
    assert trades_second[0].qty == 4
    assert book.best_ask() is None
    assert book.depth() == {"bids": 0, "asks": 0}


def test_fifo_priority():
    book = OrderBook()
    book.add(Order(order_id="ask-1", side=Side.SELL, price=100, qty=5, ts=1))
    book.add(Order(order_id="ask-2", side=Side.SELL, price=100, qty=5, ts=2))

    trades = book.add(Order(order_id="buy-1", side=Side.BUY, price=100, qty=7, ts=3))

    assert len(trades) == 2
    assert trades[0].maker_order_id == "ask-1"
    assert trades[0].qty == 5
    assert trades[1].maker_order_id == "ask-2"
    assert trades[1].qty == 2
    assert book.best_ask() == 100
    assert book.depth()["asks"] == 3


def test_cancel_behavior():
    book = OrderBook()
    book.add(Order(order_id="bid-1", side=Side.BUY, price=101, qty=3, ts=1))
    book.add(Order(order_id="bid-2", side=Side.BUY, price=100, qty=2, ts=2))

    assert book.cancel("bid-1") is True
    assert book.best_bid() == 100
    assert book.depth()["bids"] == 2
    assert book.cancel("missing") is False

    trades = book.add(Order(order_id="sell-1", side=Side.SELL, price=100, qty=1, ts=3))
    assert len(trades) == 1
    assert trades[0].maker_order_id == "bid-2"
    assert book.depth()["bids"] == 1


def test_invalid_input_rejection():
    book = OrderBook()
    with pytest.raises(ValueError):
        book.add(Order(order_id="", side=Side.BUY, price=1, qty=1, ts=0))
    with pytest.raises(ValueError):
        book.add(Order(order_id="o-1", side=Side.BUY, price=0, qty=1, ts=0))
    with pytest.raises(ValueError):
        book.add(Order(order_id="o-2", side=Side.BUY, price=1, qty=0, ts=0))

    book.add(Order(order_id="o-3", side=Side.SELL, price=5, qty=1, ts=1))
    with pytest.raises(ValueError):
        book.add(Order(order_id="o-3", side=Side.BUY, price=5, qty=1, ts=2))
