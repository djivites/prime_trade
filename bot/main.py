"""Bot main entry point.

Wrapper redirecting execution to the Typer CLI app.
"""

from bot.cli import app

if __name__ == "__main__":
    app()
