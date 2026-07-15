# Binance Futures Testnet Trading Bot

A simplified CLI trading bot that places MARKET and LIMIT orders on Binance
Futures Testnet (USDT-M), with input validation, structured
logging, and clean separation between the API client and the CLI layer.

**Author:** Vishal Sahu

## Project Structure
```
trading_bot/
  bot/
    __init__.py
    client.py          # Signed REST client for Binance Futures Testnet
    orders.py           # Order placement logic (validation -> API -> logging)
    validators.py       # Input validation, independent of the API layer
    logging_config.py   # File + console logging setup
  cli.py                 # CLI entry point (argparse)
  logs/
    trading_bot.log      # Populated automatically when you run orders
  README.md
  requirements.txt
```

## Setup

> **Note:** Binance retired the old GitHub-login Futures Testnet
> (`testnet.binancefuture.com`) in August 2025 and folded it into **Demo
> Trading**, which now runs on a different REST base URL. This bot targets
> the current setup.

1. **Create a Binance.com account** (regular email signup — this is now
   required; the old separate GitHub-only testnet login no longer exists).

2. **Open Demo Trading**
   From your account/profile menu, open **Demo Trading** (`demo.binance.com`).
   It auto-funds a simulated USDT balance for Futures.

3. **Generate a Demo API key**
   Inside Demo Trading, go to **API Management** and create a Demo API key +
   secret. This is separate from any live/real API key on your account —
   only use the Demo one here.

4. REST calls in this bot go to `https://demo-fapi.binance.com`, Binance's
   current Demo Trading API base URL.

5. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

6. **Set your credentials** (either works)
   - Environment variables:
     ```bash
     export BINANCE_API_KEY="your_testnet_key"
     export BINANCE_API_SECRET="your_testnet_secret"
     ```
   - Or create a `.env` file in the project root:
     ```
     BINANCE_API_KEY=your_testnet_key
     BINANCE_API_SECRET=your_testnet_secret
     ```

## How to Run

**Dry run** (validates and prints the order, no API call — useful to sanity-check input first):
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
```

**Market order:**
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

**Limit order:**
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

You can also pass credentials explicitly instead of using env vars:
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 \
  --api-key YOUR_KEY --api-secret YOUR_SECRET
```

## Output

Every run prints:
1. An **order request summary** (symbol, side, type, quantity, price)
2. The **order response** (orderId, status, executedQty, avgPrice) on success
3. A clear **success/failure message**

Every request, response, and error is also written to `logs/trading_bot.log`
with timestamps, satisfying the assignment's logging requirement — no need
to configure anything extra, it happens automatically on every run.

## Design Notes / Assumptions

- **Base URL:** the assignment references `testnet.binancefuture.com`, but
  Binance retired that web interface in August 2025 in favor of Demo
  Trading, whose current REST base URL is `https://demo-fapi.binance.com`.
  This bot targets the current, working endpoint; the base URL is a single
  constant in `bot/client.py` if it needs to be pointed elsewhere.
- Used direct REST calls (`requests`) with manual HMAC-SHA256 signing rather
  than the `python-binance` library, to keep the signing/request flow fully
  transparent and avoid futures-testnet compatibility quirks in third-party
  wrappers.
- `timeInForce` defaults to `GTC` (Good-Till-Cancelled) for LIMIT orders
  since the assignment didn't specify one.
- Validation (symbol format, side, order type, quantity > 0, price required
  for LIMIT) happens client-side before any API call, so bad input never
  wastes an API round-trip.
- `--dry-run` is an added convenience (not in the original spec) so
  reviewers/graders can verify the request-building logic without needing
  live testnet credentials.

## Error Handling

- **Invalid input** (bad symbol, missing price, non-numeric quantity, etc.)
  is caught before any network call and printed clearly, logged as
  `VALIDATION FAILED`.
- **Binance API errors** (e.g. insufficient balance, invalid symbol,
  rate limits) are caught, logged with the Binance error code/message, and
  surfaced to the user without a raw stack trace.
- **Network failures** (timeouts, DNS errors, connection refused) are caught
  separately and logged as `NETWORK ERROR` / `ORDER FAILED (network)`.
