"""Order placement logic - sits between the CLI and the API client.

Keeping this separate from cli.py means the same functions could be
called from a future UI layer, a test suite, or a script without
touching argparse at all.
"""
from __future__ import annotations

import logging

from .client import BinanceAPIError, BinanceFuturesTestnetClient, NetworkError
from .validators import validate_order_input

logger = logging.getLogger("trading_bot")


def place_order(client: BinanceFuturesTestnetClient, **raw_input) -> dict:
    """Validate input, place the order, and return a normalized result dict.

    raw_input keys: symbol, side, order_type, quantity, price
    Returns: {"ok": bool, "request": {...}, "response": {...} | None, "error": str | None}
    """
    order = validate_order_input(**raw_input)

    logger.info(
        "ORDER REQUEST | symbol=%s side=%s type=%s qty=%s price=%s",
        order["symbol"], order["side"], order["order_type"],
        order["quantity"], order["price"],
    )

    try:
        response = client.place_order(
            symbol=order["symbol"],
            side=order["side"],
            order_type=order["order_type"],
            quantity=order["quantity"],
            price=order["price"],
        )
        logger.info(
            "ORDER SUCCESS | orderId=%s status=%s executedQty=%s avgPrice=%s",
            response.get("orderId"), response.get("status"),
            response.get("executedQty"), response.get("avgPrice"),
        )
        return {"ok": True, "request": order, "response": response, "error": None}

    except BinanceAPIError as exc:
        logger.error("ORDER FAILED (API error) | %s", exc)
        return {"ok": False, "request": order, "response": None, "error": str(exc)}

    except NetworkError as exc:
        logger.error("ORDER FAILED (network) | %s", exc)
        return {"ok": False, "request": order, "response": None, "error": str(exc)}
