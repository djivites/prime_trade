"""Command Line Interface (CLI) implementation using Typer.

Exposes commands to place orders, fetch account balances, and query symbol exchange info.
Includes rich terminal outputs, tables, and colored validation feedback.
"""

import sys
from typing import Optional, Tuple
from decimal import Decimal
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.theme import Theme

from bot.config import Config
from bot.client.client import BinanceFuturesClient
from bot.services.orders import OrderService
from bot.exceptions import (
    ValidationError,
    InvalidSymbolError,
    InsufficientBalanceError,
    BinanceAPIError,
    NetworkError,
    BotError,
    ConfigError
)
from bot.utils.logger import logger
from bot.utils.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price
)

# Custom color theme for our premium terminal UI
bot_theme = Theme({
    "info": "cyan",
    "warning": "yellow",
    "error": "bold red",
    "success": "bold green",
    "buy": "bold green",
    "sell": "bold red",
    "accent": "bold magenta"
})

# Initialize Typer app and Rich Console with custom theme
app = typer.Typer(
    name="binance-bot",
    help="Binance Futures Testnet (USDT-M) Trading Bot CLI",
    add_completion=False
)
console = Console(theme=bot_theme)


def get_client_and_service() -> Tuple[BinanceFuturesClient, OrderService]:

    """Helper method to initialize and return verified client and order service.

    :return: A tuple of (BinanceFuturesClient, OrderService)
    """
    # Verify environment keys
    Config.validate()
    
    # Instantiate client and sync server time
    client = BinanceFuturesClient(
        api_key=Config.BINANCE_API_KEY,
        api_secret=Config.BINANCE_API_SECRET,
        base_url=Config.BINANCE_BASE_URL
    )
    client.check_connectivity()
    client.verify_authentication()
    
    order_service = OrderService(client=client)
    return client, order_service


@app.command(
    name="place-order",
    help="""
    Places a MARKET or LIMIT order on Binance Futures Testnet.
    
    Examples:
      Market BUY 0.002 BTC:
        python -m bot.cli place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.002
      
      Limit SELL 0.001 BTC at $68,500:
        python -m bot.cli place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 68500
    """
)
def place_order(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair (e.g. BTCUSDT, ETHUSDT)"),
    side: str = typer.Option(..., "--side", "-d", help="Execution side: BUY or SELL"),
    order_type: str = typer.Option(..., "--type", "--order-type", "-t", help="Execution order type: MARKET or LIMIT"),
    quantity: str = typer.Option(..., "--quantity", "--qty", "-q", help="Asset trade size (must be positive)"),
    price: Optional[str] = typer.Option(None, "--price", "-p", help="Limit price (Required only for LIMIT orders)"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip interactive confirmation prompt before execution")
) -> None:
    """CLI handler for placing MARKET and LIMIT orders."""
    logger.info("CLI execution: place-order started.")
    
    # 1. Perform parameter validations BEFORE hitting the network
    try:
        valid_symbol = validate_symbol(symbol)
        valid_side = validate_side(side)
        valid_type = validate_order_type(order_type)
        valid_qty = validate_quantity(quantity)
        valid_price = validate_price(price, valid_type)
    except ValidationError as ve:
        console.print(Panel(f"[bold red]Validation Error:[/bold red] {ve}", title="[red]Invalid Parameters[/red]", border_style="red"))
        logger.error(f"CLI validation error: {ve}")
        raise typer.Exit(code=1)

    # 2. Render Order Request Summary Panel
    req_table = Table(title="Order Request Summary", header_style="bold magenta", show_header=True)
    req_table.add_column("Parameter", style="cyan")
    req_table.add_column("Value", style="bold white")
    
    req_table.add_row("Symbol", valid_symbol)
    side_color = "green" if valid_side == "BUY" else "red"
    req_table.add_row("Side", f"[{side_color}]{valid_side}[/{side_color}]")
    req_table.add_row("Order Type", valid_type)
    req_table.add_row("Quantity", str(valid_qty))
    req_table.add_row("Limit Price", str(valid_price) if valid_price else "MARKET PRICE")
    
    console.print(req_table)
    console.print()

    # Interactive Confirmation Prompt (Bonus Feature)
    if not yes:
        confirm_msg = f"Do you want to proceed with executing this {valid_type} {valid_side} order?"
        if not typer.confirm(confirm_msg, default=False):
            console.print("[warning]Order placement cancelled by user.[/warning]")
            logger.info("CLI execution: place-order cancelled by user prompt.")
            raise typer.Exit(code=0)
        console.print()

    # 3. Setup Connection & Place Order
    try:
        with console.status("[bold green]Establishing connection and submitting order to Testnet...") as status:
            client, order_service = get_client_and_service()

            
            if valid_type == "MARKET":
                response = order_service.place_market_order(
                    symbol=valid_symbol,
                    side=valid_side,
                    quantity=str(valid_qty)
                )
            else:
                response = order_service.place_limit_order(
                    symbol=valid_symbol,
                    side=valid_side,
                    quantity=str(valid_qty),
                    price=str(valid_price)
                )

        # 4. Display Formatted Order Response Summary
        res_table = Table(title="Executed Order Response details", header_style="bold green", show_header=True)
        res_table.add_column("Field", style="cyan")
        res_table.add_column("Value", style="bold white")
        
        res_table.add_row("Order ID", str(response.order_id))
        res_table.add_row("Client Order ID", response.client_order_id)
        res_table.add_row("Symbol", response.symbol)
        res_table.add_row("Side", f"[{side_color}]{response.side}[/{side_color}]")
        res_table.add_row("Order Type", response.order_type)
        res_table.add_row("Status", f"[bold green]{response.status}[/bold green]")
        res_table.add_row("Quantity", f"{response.quantity:.8f}".rstrip('0').rstrip('.'))
        res_table.add_row("Limit Price set", f"{response.price:.8f}".rstrip('0').rstrip('.'))
        res_table.add_row("Cumulative Filled Qty", f"{response.cumulative_filled_qty:.8f}".rstrip('0').rstrip('.'))
        res_table.add_row("Average execution price", f"{response.average_price:.4f}" if response.average_price > 0 else "N/A")
        res_table.add_row("Time in Force", response.time_in_force)
        res_table.add_row("Transaction Time", str(response.transaction_time))
        
        console.print(Panel(res_table, title="[green]ORDER PLACED SUCCESSFULLY[/green]", border_style="green", expand=False))
        logger.info(f"CLI execution: place-order succeeded. Order ID: {response.order_id}")
        
    except ConfigError as ce:
        console.print(Panel(f"[bold red]Configuration Error:[/bold red] {ce}\nPlease ensure API keys are set in your .env file.", title="[red]Setup Failed[/red]", border_style="red"))
        logger.error(f"CLI config failure: {ce}")
        raise typer.Exit(code=1)
    except InvalidSymbolError as se:
        console.print(Panel(f"[bold red]Invalid Symbol:[/bold red] {se}", title="[red]Asset Unsupported[/red]", border_style="red"))
        logger.error(f"CLI invalid symbol: {se}")
        raise typer.Exit(code=1)
    except InsufficientBalanceError as ib:
        console.print(Panel(f"[bold red]Margin Rejection:[/bold red] {ib}", title="[red]Insufficient Funds[/red]", border_style="red"))
        logger.error(f"CLI balance error: {ib}")
        raise typer.Exit(code=1)
    except BinanceAPIError as ae:
        console.print(Panel(f"[bold red]Binance API Error:[/bold red] {ae}", title="[red]API Request Rejected[/red]", border_style="red"))
        logger.error(f"CLI API rejection: {ae}")
        raise typer.Exit(code=1)
    except NetworkError as ne:
        console.print(Panel(f"[bold red]Network Timeout/Failure:[/bold red] {ne}", title="[red]Connection Error[/red]", border_style="red"))
        logger.error(f"CLI network error: {ne}")
        raise typer.Exit(code=1)
    except BotError as be:
        console.print(Panel(f"[bold red]System Execution Error:[/bold red] {be}", title="[red]Execution Failure[/red]", border_style="red"))
        logger.error(f"CLI general error: {be}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(Panel(f"[bold red]Unexpected Failure:[/bold red] {e}", title="[red]Critical Error[/red]", border_style="red"))
        logger.critical(f"CLI unexpected error: {e}", exc_info=True)
        raise typer.Exit(code=1)


@app.command(
    name="account-info",
    help="""
    Fetches account balances and positions details from Binance Futures USDT-M Testnet.
    
    Example:
      python -m bot.cli account-info
    """
)
def account_info() -> None:
    """CLI handler for querying account parameters and asset balances."""
    logger.info("CLI execution: account-info started.")
    try:
        with console.status("[bold green]Querying account details from Testnet...") as status:
            client, _ = get_client_and_service()
            info = client.get_account_info()
        
        # 1. Render Account Asset Balances Table
        assets_table = Table(title="Wallet Asset Balances", header_style="bold cyan", show_header=True)
        assets_table.add_column("Asset", style="yellow")
        assets_table.add_column("Wallet Balance", style="white")
        assets_table.add_column("Available Balance", style="white")
        assets_table.add_column("Margin Balance", style="white")
        
        assets = info.get("assets", [])
        for asset_data in assets:
            wallet_bal = float(asset_data.get("walletBalance", 0))
            # Only display assets with active values to keep terminal clean
            if wallet_bal > 0 or asset_data.get("asset") == "USDT":
                assets_table.add_row(
                    asset_data.get("asset"),
                    f"{wallet_bal:.4f}",
                    f"{float(asset_data.get('availableBalance', 0)):.4f}",
                    f"{float(asset_data.get('marginBalance', 0)):.4f}"
                )
        
        console.print(assets_table)
        console.print()

        # 2. Render Open Positions Table
        positions_table = Table(title="Open Active Positions", header_style="bold magenta", show_header=True)
        positions_table.add_column("Symbol", style="cyan")
        positions_table.add_column("Entry Price", style="white")
        positions_table.add_column("Quantity", style="white")
        positions_table.add_column("Unrealized PnL", style="white")
        
        positions = info.get("positions", [])
        active_positions_count = 0
        for pos in positions:
            pos_amt = float(pos.get("positionAmt", 0))
            if pos_amt != 0:
                active_positions_count += 1
                pnl = float(pos.get("unrealizedProfit", 0))
                pnl_style = "green" if pnl >= 0 else "red"
                positions_table.add_row(
                    pos.get("symbol"),
                    f"{float(pos.get('entryPrice', 0)):.4f}",
                    str(pos_amt),
                    f"[{pnl_style}]{pnl:+.4f}[/{pnl_style}]"
                )

        if active_positions_count > 0:
            console.print(positions_table)
        else:
            console.print("[info]No active open positions on account.[/info]")
            
        logger.info("CLI execution: account-info completed.")
        
    except Exception as e:
        console.print(Panel(f"[bold red]Failed to retrieve account details:[/bold red] {e}", title="[red]Query Error[/red]", border_style="red"))
        logger.error(f"CLI account info query error: {e}", exc_info=True)
        raise typer.Exit(code=1)


@app.command(
    name="symbol-info",
    help="""
    Queries exchange metadata and rules for a symbol on Binance Futures Testnet.
    
    Example:
      python -m bot.cli symbol-info --symbol BTCUSDT
    """
)
def symbol_info(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair symbol (e.g. BTCUSDT)")
) -> None:
    """CLI handler for querying trading filters and exchange configuration."""
    logger.info(f"CLI execution: symbol-info started for {symbol}.")
    try:
        with console.status(f"[bold green]Querying exchange info for {symbol}...") as status:
            client, _ = get_client_and_service()
            sym_data = client.get_symbol_info(symbol)
            
        # Display Symbol Metadata parameters
        table = Table(title=f"Exchange Info: {sym_data.get('symbol')}", header_style="bold cyan", show_header=True)
        table.add_column("Filter/Rule", style="cyan")
        table.add_column("Details", style="white")
        
        table.add_row("Status", sym_data.get("status"))
        table.add_row("Required Margin Asset", sym_data.get("marginAsset"))
        table.add_row("Base Asset", sym_data.get("baseAsset"))
        table.add_row("Quote Asset", sym_data.get("quoteAsset"))
        table.add_row("Contract Type", sym_data.get("contractType"))
        table.add_row("Underlying Type", sym_data.get("underlyingType"))
        
        # Parse filter configurations
        filters = sym_data.get("filters", [])
        for filt in filters:
            filt_type = filt.get("filterType")
            if filt_type == "PRICE_FILTER":
                table.add_row("Min Price Limit", filt.get("minPrice"))
                table.add_row("Max Price Limit", filt.get("maxPrice"))
                table.add_row("Price Step Size", filt.get("tickSize"))
            elif filt_type == "LOT_SIZE":
                table.add_row("Min Order Quantity", filt.get("minQty"))
                table.add_row("Max Order Quantity", filt.get("maxQty"))
                table.add_row("Qty Step Size", filt.get("stepSize"))
                
        console.print(table)
        logger.info(f"CLI execution: symbol-info completed for {symbol}.")
        
    except ValidationError as ve:
        console.print(Panel(f"[bold red]Validation Error:[/bold red] {ve}", title="[red]Invalid Pair[/red]", border_style="red"))
        logger.error(f"CLI validation error on symbol info: {ve}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(Panel(f"[bold red]Failed to retrieve symbol details:[/bold red] {e}", title="[red]Query Error[/red]", border_style="red"))
        logger.error(f"CLI symbol info query error: {e}", exc_info=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
