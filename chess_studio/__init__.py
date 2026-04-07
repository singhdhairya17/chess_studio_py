"""Chess Studio — Flet + python-chess desktop UI."""

__all__ = ["main"]


def __getattr__(name: str):
    if name == "main":
        from chess_studio.runner import main as m

        return m
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
