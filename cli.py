#!/usr/bin/env python3
"""CLI entry point for the simplified Binance Futures Testnet trading bot.

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

API credentials are read from environment variables BINANCE_API_KEY /
BINANCE_API_SECRET (or a .env file, if python-dotenv is installed), or can
be passed explicitly with --api-key / --api-secret.
"""
from __future__ import annotations

import argparse
import os
import sys

from bot.client import BinanceAPIError, BinanceFuturesTestnetClient, NetworkError
from bot.logging_config import setup_logger
from bot.orders import place_order
from bot.validators import ValidationError

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

logger = setup_logger()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET / LIMIT orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"])
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "market", "limit"],
    )
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.01")
    parser.add_argument("--price", help="Required for LIMIT orders")
    parser.add_argument("--api-key", dest="api_key", default=os.getenv("BINANCE_API_KEY"))
    parser.add_argument("--api-secret", dest="api_secret", default=os.getenv("BINANCE_API_SECRET"))
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Validate and print the order that WOULD be sent, without calling the API.",
    )
    return parser


def print_summary(order: dict) -> None:
    print("\n--- Order Request Summary ---")
    print(f"  Symbol      : {order['symbol']}")
    print(f"  Side        : {order['side']}")
    print(f"  Type        : {order['order_type']}")
    print(f"  Quantity    : {order['quantity']}")
    if order["price"] is not None:
        print(f"  Price       : {order['price']}")
    print("------------------------------\n")


def print_response(response: dict) -> None:
    print("--- Order Response ---")
    print(f"  orderId      : {response.get('orderId')}")
    print(f"  status       : {response.get('status')}")
    print(f"  executedQty  : {response.get('executedQty')}")
    print(f"  avgPrice     : {response.get('avgPrice')}")
    print("-----------------------\n")


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    from bot.validators import validate_order_input

    try:
        order = validate_order_input(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValidationError as exc:
        logger.error("VALIDATION FAILED | %s", exc)
        print(f"[ERROR] Invalid input: {exc}")
        return 1

    print_summary(order)

    if args.dry_run:
        print("[OK] Dry run only - no order was sent.")
        return 0

    if not args.api_key or not args.api_secret:
        msg = (
            "Missing API credentials. Set BINANCE_API_KEY / BINANCE_API_SECRET "
            "env vars, use a .env file, or pass --api-key/--api-secret."
        )
        logger.error(msg)
        print(f"[ERROR] {msg}")
        return 1

    client = BinanceFuturesTestnetClient(api_key=args.api_key, api_secret=args.api_secret)

    result = place_order(
        client,
        symbol=order["symbol"],
        side=order["side"],
        order_type=order["order_type"],
        quantity=order["quantity"],
        price=order["price"],
    )

    if result["ok"]:
        print_response(result["response"])
        print("[OK] Order placed successfully.")
        return 0
    else:
        print(f"[ERROR] Order failed: {result['error']}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
