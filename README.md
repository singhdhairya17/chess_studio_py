# Chess Studio (Flet + python-chess)

Small chess demo with a **Material-style** UI ([Flet](https://flet.dev/)), **standard rules** via [python-chess](https://python-chess.readthedocs.io/), and optional **Stockfish** for Human vs AI.

## Project layout

```
chessgui/
├── app.py                 # Entry: runs Flet (thin launcher)
├── requirements.txt
├── README.md
└── chess_studio/          # Application package
    ├── __init__.py        # Public export: main
    ├── runner.py          # Window + theme bootstrap, wires ChessApp to Page
    ├── game.py            # ChessApp: board UI, timers, dialogs, controls
    ├── theme.py           # Colors and ButtonStyle tokens, apply_page_theme()
    └── chess_core.py      # Stockfish path, clocks, square/move helpers, piece glyphs
```

- **`chess_core.py`** — no Flet; pure `python-chess` helpers and config.
- **`theme.py`** — look-and-feel only.
- **`game.py`** — all interactive behavior and layout.
- **`runner.py`** — `main(page)` used by `ft.run(main)`.

## Run

```bash
pip install -r requirements.txt
python app.py
```

Alternative:

```bash
python -m chess_studio.runner
```

(Requires running from the project root so `chess_studio` is importable.)

## AI (optional)

Install [Stockfish](https://stockfishchess.org/download/) and either:

- Set the environment variable `STOCKFISH_PATH` to the engine executable, or  
- Edit the default path in `chess_studio/chess_core.py` (`DEFAULT_STOCKFISH`).

Without Stockfish, **Human vs Human** still works.

## Play

1. Choose time control, toggle **Human vs AI** if you want Black played by the engine.  
2. **Start Game** — click a piece, then a highlighted square to move.  
3. Promotions default to **queen** (standard for simple UIs).

## License

MIT
