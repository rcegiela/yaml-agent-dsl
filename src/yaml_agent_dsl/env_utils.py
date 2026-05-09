"""Environment loading helpers."""

from __future__ import annotations


def load_dotenv_if_available() -> None:
    """Load variables from `.env` if python-dotenv is installed."""
    try:
        from dotenv import load_dotenv
    except Exception:
        return
    load_dotenv(override=False)
