"""Thin wrapper around the Binance Futures (USDT-M) Testnet REST API.

Implemented with plain `requests` + manual HMAC-SHA256 signing rather than
the `python-binance` package, so the signing/request flow is fully visible
and there's no dependency on futures-testnet quirks in third-party libs.

Every request, response and error is logged via the shared logger so the
assignment's logging requirement is satisfied automatically.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot")


class BinanceAPIError(Exception):
    """Raised when Binance returns an error response (4xx/5xx with a Binance error code)."""

    def __init__(self, status_code: int, code: Any, msg: str):
        self.status_code = status_code
        self.code = code
        self.msg = msg
        super().__init__(f"Binance API error {code}: {msg} (HTTP {status_code})")


class NetworkError(Exception):
    """Raised on connection failures, timeouts, DNS errors, etc."""


class BinanceFuturesTestnetClient:
    """Minimal signed REST client for Binance Futures Testnet (USDT-M)."""

    # Binance retired the old testnet.binancefuture.com web UI in Aug 2025 and
    # folded it into "Demo Trading" (demo.binance.com), which uses a new REST
    # base URL. Demo API keys are generated from Demo Trading > API Management
    # inside a regular Binance.com account (GitHub-only testnet login is gone).
    BASE_URL = "https://demo-fapi.binance.com"
    RECV_WINDOW = 5000
    TIMEOUT = 10  # seconds

    def __init__(self, api_key: str, api_secret: str, base_url: str | None = None):
        if not api_key or not api_secret:
            raise ValueError("API key and secret are required.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url or self.BASE_URL
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # -- internals ---------------------------------------------------

    def _sign(self, params: dict) -> dict:
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = self.RECV_WINDOW
        query = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"), query.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, path: str, params: dict | None = None, signed: bool = True):
        params = params or {}
        url = f"{self.base_url}{path}"

        if signed:
            params = self._sign(params)

        logger.debug("API REQUEST %s %s params=%s", method, path, _redact(params))

        try:
            resp = self.session.request(method, url, params=params, timeout=self.TIMEOUT)
        except requests.exceptions.RequestException as exc:
            logger.error("NETWORK ERROR on %s %s: %s", method, path, exc)
            raise NetworkError(f"Network failure calling {path}: {exc}") from exc

        logger.debug("API RESPONSE %s %s status=%s body=%s", method, path, resp.status_code, resp.text)

        try:
            data = resp.json()
        except ValueError:
            data = {"raw": resp.text}

        if not resp.ok:
            code = data.get("code") if isinstance(data, dict) else None
            msg = data.get("msg") if isinstance(data, dict) else str(data)
            logger.error("BINANCE ERROR %s %s -> code=%s msg=%s", method, path, code, msg)
            raise BinanceAPIError(resp.status_code, code, msg or "Unknown error")

        return data

    # -- public endpoints ---------------------------------------------

    def ping(self):
        """Test connectivity to the testnet (unsigned)."""
        return self._request("GET", "/fapi/v1/ping", signed=False)

    def get_account(self):
        return self._request("GET", "/fapi/v2/account")

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """Place an order on Futures Testnet.

        order_type: MARKET | LIMIT
        """
        params = {
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
        }

        if order_type == "MARKET":
            params["type"] = "MARKET"
        elif order_type == "LIMIT":
            params["type"] = "LIMIT"
            params["price"] = price
            params["timeInForce"] = time_in_force
        else:
            raise ValueError(f"Unsupported order_type: {order_type}")

        logger.info("Placing order: %s", params)
        return self._request("POST", "/fapi/v1/order", params)


def _redact(params: dict) -> dict:
    """Never log the signature in full."""
    redacted = dict(params)
    if "signature" in redacted:
        redacted["signature"] = redacted["signature"][:8] + "...redacted"
    return redacted
