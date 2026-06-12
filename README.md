# Binance Futures Testnet Trading Bot (USDT-M)

A production-grade, zero-dependency, lightweight Command-Line Interface (CLI) trading bot for placing MARKET and LIMIT orders on the Binance Futures Testnet (USDT-M). Built with Python 3.x, structured around clean architecture principles, and styled with `rich` panels, confirmation checkpoints, and table layouts.

---

## 🏗️ System Architecture

The following ASCII diagram illustrates the modular design and request flow of the trading bot:

```text
       [ User Command Line Input ]
                    │
                    ▼
     ┌─────────────────────────────┐
     │        CLI Controller       │  <-- parses arguments, traps signals,
     │        (bot/cli.py)         │      checks configs, handles prompts
     └──────────────┬──────────────┘
                    │ (validates parameters locally)
                    ▼
     ┌─────────────────────────────┐
     │      Validation Engine      │  <-- symbol regex, BUY/SELL limits,
     │ (bot/utils/validators.py)   │      positive Decimal checks
     └──────────────┬──────────────┘
                    │ (passes parsed data models)
                    ▼
     ┌─────────────────────────────┐
     │        Order Service        │  <-- business orchestration, parses API
     │  (bot/services/orders.py)   │      payloads, maps domain exceptions
     └──────────────┬──────────────┘
                    │ (REST request execution)
                    ▼
     ┌─────────────────────────────┐
     │     Binance API Client      │  <-- wraps python-binance, syncs clock
     │  (bot/client/client.py)     │      offsets, monitors rate limits
     └──────────────┬──────────────┘
                    │
                    ▼
     [ Binance Futures Testnet API ] (REST: https://testnet.binancefuture.com)
```

---

## 🌟 Key Features

1.  **Modern Typer CLI Interface**: Built using `typer` to provide parameter guidelines, clear usage examples, interactive bypass flags, and helper printouts.
2.  **Visual Terminal Layouts**: Uses `rich` console interfaces to output request tables, loading frames, completed execution models, and warning blocks.
3.  **Order Execution Confirmation Prompt (Bonus Feature)**: Prevents fat-finger execution errors by presenting a confirmation checkpoint before hitting the network. Bypassed with `--yes` / `-y`.
4.  **Decoupled Domain Data Models**: Standardizes inputs/outputs with dataclasses (`OrderRequest`/`OrderResponse`) keeping service logic clean from raw dictionary response structures.
5.  **Strict Validation Safeguards**: Validates quantity limits, symbol casing, side parameters, and conditional price flags using Python `decimal.Decimal` to avoid rounding inconsistencies.
6.  **Server Clock Drift Synchronization**: Syncs local time offsets against `/fapi/v1/time` to resolve timestamp mismatch errors (`-1021`).
7.  **Rate-Limit tracking**: Automatically parses used weights in REST response headers to proactively log rate warnings.
8.  **Automated Logging Rotation**: Directs detailed wire logs and stack traces to `logs/bot.log` using `RotatingFileHandler` to prevent disk overflow.

---

## 📂 Project Structure

```text
binance_bot/
├── .env.example              # Template for environment configuration
├── .gitignore                # Git ignores for logs, local credentials, and cache
├── README.md                 # Project README documentation
├── requirements.txt          # Package dependencies
├── test_connection.py        # Connection check testing script
├── test_market_order.py      # Market execution testing script
├── test_limit_order.py       # Limit execution testing script
├── bot/
│   ├── __init__.py
│   ├── cli.py                # Typer CLI Entry Point (Commands handler)
│   ├── config.py             # ConfigLoader & API credentials manager
│   ├── exceptions.py         # Custom exceptions hierarchy
│   ├── client/
│   │   ├── __init__.py
│   │   └── client.py         # API client wrapping python-binance
│   ├── models/
│   │   ├── __init__.py
│   │   └── order_models.py   # Dataclasses for request/response standardization
│   ├── services/
│   │   ├── __init__.py
│   │   └── orders.py         # Order execution service coordinator
│   └── utils/
│       ├── __init__.py
│       ├── logger.py         # Thread-safe logger configuration
│       └── validators.py     # Parameter validation constraints
├── logs/
│   └── sample_bot.log        # Sample execution logs (market, limit, errors)
└── tests/
    ├── __init__.py
    ├── test_cli.py           # CLI commands test coverage
    ├── test_client.py        # Network mock test coverage
    ├── test_service.py       # Order service mapping checks
    └── test_validators.py    # Parameters validation test coverage
```

---

## ⚙️ Setup & Installation

### Step 1: Clone and Navigate to Directory
```bash
cd d:/internship
```

### Step 2: Set Up Virtual Environment
Create and activate a virtual environment to isolate project packages:
```bash
python -m venv .venv
# On Windows (PowerShell):
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate
```

### Step 3: Install Required Packages
```bash
pip install -r requirements.txt
```

---

## 🔑 Binance Futures Testnet Account Setup

To run live test orders, you must create a Testnet account and load credentials:

1.  Go to the [Binance Futures Testnet Portal](https://testnet.binancefuture.com) and log in (register with an email/Google account if you don't have one).
2.  Once logged in, look at the **API Key** section in your dashboard.
3.  Click **Generate API Key** and record your **API Key** and **Secret Key**.
4.  Copy the environment template in your repository root:
    ```bash
    cp .env.example .env
    ```
5.  Open the newly created `.env` file and insert your credentials:
    ```env
    BINANCE_API_KEY=your_copied_api_key_here
    BINANCE_API_SECRET=your_copied_api_secret_here
    BINANCE_BASE_URL=https://testnet.binancefuture.com
    ```

---

## 🚀 Usage Guide & CLI Commands

You can run the bot commands using Python module execution: `python -m bot.cli [COMMAND] [OPTIONS]`.

### 1. Show Help & Option Options
```bash
python -m bot.cli --help
```

### 2. Retrieve Account Information
Queries and displays wallet asset balances and active open positions:
```bash
python -m bot.cli account-info
```

### 3. Retrieve Symbol Filters & Exchange Status
Queries trading rules, tick limits, and pricing steps for a pair (e.g. `BTCUSDT`):
```bash
python -m bot.cli symbol-info --symbol BTCUSDT
```

### 4. Place a Market Buy Order (Interactive confirmation prompted)
```bash
python -m bot.cli place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### 5. Place a Limit Sell Order (Confirmation bypassed with `-y`)
```bash
python -m bot.cli place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.002 --price 72000 --yes
```

---

## 🛡️ Exception & Error Mapping

The bot captures all external exceptions and converts them into standardized local errors defined in [exceptions.py](file:///d:/internship/bot/exceptions.py):
*   **`ValidationError` / `InvalidSymbolError`**: Raised when symbols are invalid, quantities are zero/negative, price is missing for LIMIT, or the symbol is not supported by the exchange.
*   **`InsufficientBalanceError`**: Raised when order placement fails with Binance error codes `-2019` or `-2027` (insufficient margin/balance).
*   **`NetworkError`**: Raised for network failures, socket timeouts, or API connection issues.
*   **`BinanceAPIError`**: Mapped directly from other Binance API reject returns.

---

## 📝 Logging Configuration

*   **Console Logging**: Clean, readable notifications printed to stdout indicating basic step changes (INFO and ERROR levels).
*   **File Logging**: Detailed operations, exact API parameters, raw response payloads, and exception stacks are written to `logs/bot.log` (DEBUG level).
*   **Log Rotation**: Uses `RotatingFileHandler` with a file size limit of 5MB and a backup count of 3 files to keep disk usage light and manageable.

---

## 🧠 System Assumptions
1.  **API Connection**: The bot assumes that endpoints are active on the Binance Testnet.
2.  **Stable Clock**: Synchronizing systems checks offsets periodically but assumes that local machinery runs without constant clock frequency fluctuations.
3.  **Single Asset Margins**: The account info displays USDT as the default asset for balance metrics, matching the USDT-M Futures specifications.

---

## 🔮 Future Enhancements
*   **Websocket Stream Listener**: Realtime updates on margins, order execution reports, and book prices.
*   **Multi-Asset Collateral Check**: Support checking cross-collateral assets (e.g. BUSD, BNB) when evaluating account margin.
*   **Automated Trailing Stop Orders**: Support trailing parameters for stop losses.
