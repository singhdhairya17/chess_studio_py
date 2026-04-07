"""python-chess helpers, piece glyphs, clock presets, Stockfish path."""

from __future__ import annotations

import os
from typing import Optional

import chess

DEFAULT_STOCKFISH = r"C:\stockfish\stockfish-windows-x86-64-avx2.exe"

# Max seconds Stockfish may think per move (lower = faster, weaker; higher = slower, stronger).
STOCKFISH_MOVETIME_SEC = 0.2

TIME_PRESETS = [
    ("5 min", 5 * 60),
    ("10 min", 10 * 60),
    ("3 min", 3 * 60),
    ("1 min", 60),
]

# Monochrome chess symbols (Unicode). Do not use emoji presentation or ♟ renders tinted/wrong on Windows.
PIECE_UNICODE = {
    "K": "\u2654",
    "Q": "\u2655",
    "R": "\u2656",
    "B": "\u2657",
    "N": "\u2658",
    "P": "\u2659",
    "k": "\u265a",
    "q": "\u265b",
    "r": "\u265c",
    "b": "\u265d",
    "n": "\u265e",
    "p": "\u265f",
}

# U+FE0E = text presentation (prevents emoji color glyphs for pawns etc.)
_UNICODE_TEXT_PRESENTATION = "\ufe0e"


def piece_glyph(python_chess_symbol: str) -> str:
    ch = PIECE_UNICODE.get(python_chess_symbol, "")
    return (ch + _UNICODE_TEXT_PRESENTATION) if ch else ""


def stockfish_path() -> Optional[str]:
    path = os.environ.get("STOCKFISH_PATH", DEFAULT_STOCKFISH)
    if path and os.path.isfile(path):
        return path
    return None


def format_clock(seconds: float) -> str:
    seconds = max(0, int(seconds))
    m, s = divmod(seconds, 60)
    return f"{m}:{s:02d}"


def square_from_view(row: int, col: int) -> int:
    """UI row 0 = rank 8; col 0 = file a."""
    return chess.square(col, 7 - row)


def move_history_lines(board: chess.Board) -> list[str]:
    """
    Build numbered SAN lines like ``1. e4 e5`` from the current position's move stack.
    """
    replay = chess.Board()
    lines: list[str] = []
    moves = list(board.move_stack)
    i = 0
    num = 1
    while i < len(moves):
        w = moves[i]
        san_w = replay.san(w)
        replay.push(w)
        i += 1
        if i < len(moves):
            bmv = moves[i]
            san_b = replay.san(bmv)
            replay.push(bmv)
            i += 1
            lines.append(f"{num}. {san_w} {san_b}")
        else:
            lines.append(f"{num}. {san_w}")
        num += 1
    return lines


def pick_legal_move(board: chess.Board, from_sq: int, to_sq: int) -> Optional[chess.Move]:
    """
    Map clicked squares to a legal Move. Promotions need a piece type in python-chess;
    if several promotions exist, queen is chosen.
    """
    candidates = [m for m in board.legal_moves if m.from_square == from_sq and m.to_square == to_sq]
    if not candidates:
        return None
    for m in candidates:
        if m.promotion == chess.QUEEN:
            return m
    return candidates[0]
