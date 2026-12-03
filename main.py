"""Backward-compatible launcher for Aven on desktop systems."""

from aven.__main__ import build_banner, configure_console, main

__all__ = ["build_banner", "configure_console", "main"]


if __name__ == "__main__":
    main()
