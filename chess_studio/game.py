"""Flet UI state: board, timers, dialogs, sidebar layout."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Optional

import chess
import chess.engine
import flet as ft

from chess_studio.chess_core import (
    STOCKFISH_MOVETIME_SEC,
    TIME_PRESETS,
    format_clock,
    move_history_lines,
    pick_legal_move,
    piece_glyph,
    square_from_view,
    stockfish_path,
)
from chess_studio.theme import (
    ACCENT,
    ACCENT_SOFT,
    BTN_GHOST_STYLE,
    BTN_PRIMARY_STYLE,
    BTN_SECONDARY_STYLE,
    DARK_SQ,
    LIGHT_SQ,
    MINT_MOVE,
    OUTLINE,
    PAGE_BG,
    PIECE_COLOR_BLACK,
    PIECE_COLOR_WHITE,
    PIECE_FONT,
    SELECTED_DARK,
    SELECTED_LIGHT,
    SURFACE,
    SURFACE_RAISED,
    TEXT_MUTED,
    TEXT_PRIMARY,
)


@dataclass
class ChessApp:
    page: ft.Page
    board: chess.Board = field(default_factory=chess.Board)
    game_started: bool = False
    game_mode_ai: bool = False
    time_seconds: int = 5 * 60
    white_time: float = field(init=False)
    black_time: float = field(init=False)
    selected: Optional[int] = None
    last_clock: Optional[float] = None
    ai_engine: Optional[chess.engine.SimpleEngine] = None

    status: ft.Text = field(init=False)
    timer_white: ft.Text = field(init=False)
    timer_black: ft.Text = field(init=False)
    board_grid: Optional[ft.Column] = None
    square_controls: list = field(default_factory=list)
    move_history_text: Optional[ft.Text] = None
    _timer_running: bool = field(default=True, repr=False)

    def __post_init__(self):
        self.white_time = float(self.time_seconds)
        self.black_time = float(self.time_seconds)
        self.status = ft.Text(
            "Select options, then Start Game.",
            size=14,
            color=TEXT_MUTED,
        )
        self.timer_white = ft.Text(
            format_clock(self.white_time),
            size=22,
            weight=ft.FontWeight.W_600,
            color=TEXT_PRIMARY,
            font_family="Consolas",
        )
        self.timer_black = ft.Text(
            format_clock(self.black_time),
            size=22,
            weight=ft.FontWeight.W_600,
            color=TEXT_PRIMARY,
            font_family="Consolas",
        )

    # —— Engine ——

    def _ensure_engine(self) -> Optional[chess.engine.SimpleEngine]:
        path = stockfish_path()
        if not path:
            return None
        if self.ai_engine is None:
            try:
                self.ai_engine = chess.engine.SimpleEngine.popen_uci(path)
            except (OSError, chess.engine.EngineTerminatedError):
                self.ai_engine = None
        return self.ai_engine

    def close_engine(self):
        if self.ai_engine is not None:
            try:
                self.ai_engine.quit()
            except (chess.engine.EngineTerminatedError, BrokenPipeError, OSError):
                pass
            self.ai_engine = None

    def shutdown(self):
        """Stop background tasks and release engine (call from page.on_disconnect)."""
        self._timer_running = False
        self.close_engine()

    # —— Feedback ——

    def _show_message(self, msg: str):
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(msg, color=TEXT_PRIMARY),
            bgcolor=SURFACE_RAISED,
        )
        self.page.snack_bar.open = True
        self.page.update()

    def _open_result_dialog(self, title: str, body: str):
        def close_click(e):
            self.page.pop_dialog()
            self.page.update()

        def new_game_click(e):
            self.page.pop_dialog()
            self.new_game(e)

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(title, color=TEXT_PRIMARY, size=22, weight=ft.FontWeight.W_700),
            content=ft.Column(
                [
                    ft.Text(body, color=TEXT_MUTED, size=15),
                    ft.Container(height=8),
                    ft.Text(
                        "Start a fresh board now, or close and review the position.",
                        color=TEXT_MUTED,
                        size=12,
                    ),
                ],
                tight=True,
                spacing=0,
            ),
            actions=[
                ft.Button(
                    "Close",
                    on_click=close_click,
                    width=100,
                    height=44,
                    style=BTN_SECONDARY_STYLE,
                ),
                ft.Button(
                    "New game",
                    on_click=new_game_click,
                    width=130,
                    height=44,
                    style=BTN_PRIMARY_STYLE,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=SURFACE,
            shape=ft.RoundedRectangleBorder(radius=16),
        )
        self.page.show_dialog(dlg)
        self.page.update()

    # —— Board rendering ——

    def _sync_move_history(self):
        if self.move_history_text is None:
            return
        lines = move_history_lines(self.board)
        self.move_history_text.value = "\n".join(lines) if lines else "No moves yet."

    def _base_square_color(self, row: int, col: int) -> str:
        return LIGHT_SQ if (row + col) % 2 == 0 else DARK_SQ

    def _refresh_square_styles(self):
        legal_targets: set[int] = set()
        if self.selected is not None:
            for mv in self.board.legal_moves:
                if mv.from_square == self.selected:
                    legal_targets.add(mv.to_square)

        for row in range(8):
            for col in range(8):
                sq = square_from_view(row, col)
                cell = self.square_controls[row][col]
                base = self._base_square_color(row, col)
                light_sq = (row + col) % 2 == 0
                if self.selected == sq:
                    cell.bgcolor = SELECTED_LIGHT if light_sq else SELECTED_DARK
                    cell.border = ft.Border.all(2, ACCENT_SOFT)
                elif sq in legal_targets:
                    cell.bgcolor = base
                    cell.border = ft.Border.all(2, MINT_MOVE)
                else:
                    cell.bgcolor = base
                    cell.border = None
                piece = self.board.piece_at(sq)
                sym = piece_glyph(piece.symbol()) if piece else ""
                if piece is None:
                    txt_color = "#3d3d3d"
                elif piece.color == chess.WHITE:
                    txt_color = PIECE_COLOR_WHITE
                else:
                    txt_color = PIECE_COLOR_BLACK
                cell.content = ft.Text(
                    sym,
                    size=46,
                    weight=ft.FontWeight.W_400,
                    text_align=ft.TextAlign.CENTER,
                    color=txt_color,
                    font_family=PIECE_FONT,
                )

    def _build_board(self) -> ft.Column:
        self.square_controls = []
        cell = 62
        rows = []
        for r in range(8):
            row_cells = []
            row_ctrls = []
            for c in range(8):

                def _click(e, row=r, col=c):
                    self.page.run_task(self._on_square_click, row, col)

                cont = ft.Container(
                    width=cell,
                    height=cell,
                    alignment=ft.Alignment.CENTER,
                    border_radius=0,
                    on_click=_click,
                    content=ft.Text("", size=46, font_family=PIECE_FONT),
                )
                row_cells.append(cont)
                row_ctrls.append(cont)
            self.square_controls.append(row_ctrls)
            rows.append(ft.Row(row_cells, spacing=0))
        self._refresh_square_styles()
        self.board_grid = ft.Column(rows, spacing=0, tight=True)
        return self.board_grid

    # —— Moves & AI ——

    async def _on_square_click(self, row: int, col: int):
        if not self.game_started:
            self._show_message("Press Start Game first.")
            return

        sq = square_from_view(row, col)
        piece = self.board.piece_at(sq)

        if self.selected is not None:
            move = pick_legal_move(self.board, self.selected, sq)
            if move is not None:
                self.board.push(move)
                self.selected = None
                self._refresh_square_styles()
                self._sync_move_history()
                self._check_game_over()
                self.page.update()
                if (
                    self.game_mode_ai
                    and self.game_started
                    and not self.board.is_game_over()
                    and self.board.turn == chess.BLACK
                ):
                    await self._play_ai()
                return

        if piece and piece.color == self.board.turn:
            self.selected = sq
        else:
            self.selected = None
        self._refresh_square_styles()
        self.page.update()

    def _check_game_over(self):
        if self.board.is_checkmate():
            winner = "Black" if self.board.turn == chess.WHITE else "White"
            self.game_started = False
            self._open_result_dialog("Checkmate", f"{winner} wins.")
        elif self.board.is_stalemate():
            self.game_started = False
            self._open_result_dialog(
                "Draw — stalemate",
                "The player to move has no legal moves and is not in check. The game is a draw.",
            )
        elif self.board.is_insufficient_material():
            self.game_started = False
            self._open_result_dialog(
                "Draw",
                "Neither side has enough material to deliver checkmate. The game is a draw.",
            )

    def _compute_ai_move(self) -> Optional[chess.Move]:
        engine = self._ensure_engine()
        if engine is None:
            return None
        try:
            result = engine.play(
                self.board,
                chess.engine.Limit(time=STOCKFISH_MOVETIME_SEC),
            )
            return result.move
        except (chess.engine.EngineError, chess.engine.EngineTerminatedError):
            return None

    async def _play_ai(self):
        self.status.value = "AI thinking…"
        self.page.update()
        move = await asyncio.to_thread(self._compute_ai_move)
        if move is None:
            self.status.value = "Stockfish missing or failed — set STOCKFISH_PATH."
            self._show_message("AI unavailable. Install Stockfish or check STOCKFISH_PATH.")
            self.game_mode_ai = False
        else:
            self.board.push(move)
            self._sync_move_history()
            self._check_game_over()
            self.status.value = "Your move (White)."
        self._refresh_square_styles()
        self.timer_white.value = format_clock(self.white_time)
        self.timer_black.value = format_clock(self.black_time)
        self.page.update()

    async def timer_loop(self):
        while self._timer_running:
            try:
                await asyncio.sleep(0.25)
            except asyncio.CancelledError:
                break
            if not self._timer_running:
                break
            if not self.game_started or self.last_clock is None:
                continue
            now = time.monotonic()
            dt = now - self.last_clock
            self.last_clock = now
            if self.board.turn == chess.WHITE:
                self.white_time = max(0.0, self.white_time - dt)
            else:
                self.black_time = max(0.0, self.black_time - dt)
            self.timer_white.value = format_clock(self.white_time)
            self.timer_black.value = format_clock(self.black_time)
            if self.white_time <= 0 or self.black_time <= 0:
                self.game_started = False
                if self.white_time <= 0:
                    self._open_result_dialog(
                        "Time out",
                        "White ran out of time. Black wins.",
                    )
                else:
                    self._open_result_dialog(
                        "Time out",
                        "Black ran out of time. White wins.",
                    )
                continue
            if not self._timer_running:
                break
            try:
                self.page.update()
            except RuntimeError:
                break

    # —— Controls ——

    def start_game(self, _):
        self.board.reset()
        self.game_started = True
        self.selected = None
        self.white_time = float(self.time_seconds)
        self.black_time = float(self.time_seconds)
        self.last_clock = time.monotonic()
        self.timer_white.value = format_clock(self.white_time)
        self.timer_black.value = format_clock(self.black_time)
        self.status.value = "White to move." + (" AI plays Black." if self.game_mode_ai else "")
        self._refresh_square_styles()
        self._sync_move_history()
        self.page.update()

    def new_game(self, _):
        self.close_engine()
        self.board.reset()
        self.game_started = False
        self.selected = None
        self.last_clock = None
        self.white_time = float(self.time_seconds)
        self.black_time = float(self.time_seconds)
        self.timer_white.value = format_clock(self.white_time)
        self.timer_black.value = format_clock(self.black_time)
        self.status.value = "Board reset. Press Start Game."
        self._refresh_square_styles()
        self._sync_move_history()
        self.page.update()

    def resign(self, _):
        if not self.game_started:
            self._show_message("Press Start Game first, then you can resign.")
            return
        resigning = "White" if self.board.turn == chess.WHITE else "Black"
        winner = "Black" if self.board.turn == chess.WHITE else "White"
        self.game_started = False
        self._open_result_dialog(
            "Resignation",
            f"{resigning} resigned. {winner} wins.",
        )

    def offer_draw(self, _):
        if not self.game_started:
            self._show_message("Press Start Game first, then you can offer a draw.")
            return

        def agree(e):
            self.game_started = False
            self.selected = None
            self.last_clock = None
            self.status.value = "Draw by agreement."
            self._refresh_square_styles()
            self._sync_move_history()
            self.page.pop_dialog()
            self.page.update()
            self._open_result_dialog(
                "Draw",
                "The game ended in a draw by agreement.",
            )

        def decline(e):
            self.page.pop_dialog()
            self.page.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Offer a draw", color=TEXT_PRIMARY, size=22, weight=ft.FontWeight.W_700),
            content=ft.Text(
                "End the game as a draw?\n\n"
                'Tap "Agree to draw" to finish, or "Keep playing" to continue the game.',
                color=TEXT_MUTED,
                size=14,
            ),
            actions=[
                ft.Button(
                    "Keep playing",
                    on_click=decline,
                    width=140,
                    height=44,
                    style=BTN_SECONDARY_STYLE,
                ),
                ft.Button(
                    "Agree to draw",
                    on_click=agree,
                    width=150,
                    height=44,
                    style=BTN_PRIMARY_STYLE,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=SURFACE,
            shape=ft.RoundedRectangleBorder(radius=16),
        )
        self.page.show_dialog(dlg)
        self.page.update()

    def toggle_ai(self, e):
        self.game_mode_ai = not self.game_mode_ai
        e.control.content = "Mode: Human vs AI" if self.game_mode_ai else "Mode: Human vs Human"
        self.status.value = "AI plays Black." if self.game_mode_ai else "Two human players."
        self.page.update()

    def on_time_change(self, e):
        for label, secs in TIME_PRESETS:
            if label == e.control.value:
                self.time_seconds = secs
                if not self.game_started:
                    self.white_time = float(secs)
                    self.black_time = float(secs)
                    self.timer_white.value = format_clock(self.white_time)
                    self.timer_black.value = format_clock(self.black_time)
                self.page.update()
                break

    # —— Root layout ——

    def build(self) -> ft.Control:
        time_dd = ft.Dropdown(
            label="Time control",
            width=228,
            value=TIME_PRESETS[0][0],
            options=[ft.dropdown.Option(k) for k, _ in TIME_PRESETS],
            on_select=self.on_time_change,
            filled=True,
            bgcolor=SURFACE_RAISED,
            border_color=OUTLINE,
            color=TEXT_PRIMARY,
            label_style=ft.TextStyle(color=TEXT_MUTED, size=13),
            border_radius=10,
        )

        clock_card = ft.Container(
            bgcolor=SURFACE_RAISED,
            border_radius=12,
            border=ft.Border.all(1, OUTLINE),
            padding=16,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                width=10,
                                height=10,
                                border_radius=5,
                                bgcolor="#f5f2eb",
                                border=ft.Border.all(1, OUTLINE),
                            ),
                            ft.Text("White", color=TEXT_MUTED, size=13, weight=ft.FontWeight.W_500),
                            self.timer_white,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(height=8),
                    ft.Row(
                        [
                            ft.Container(
                                width=10,
                                height=10,
                                border_radius=5,
                                bgcolor="#2a2420",
                                border=ft.Border.all(1, OUTLINE),
                            ),
                            ft.Text("Black", color=TEXT_MUTED, size=13, weight=ft.FontWeight.W_500),
                            self.timer_black,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ],
                spacing=0,
                tight=True,
            ),
        )

        sidebar = ft.Container(
            width=292,
            padding=24,
            bgcolor=SURFACE,
            border_radius=16,
            border=ft.Border.all(1, OUTLINE),
            shadow=ft.BoxShadow(
                blur_radius=28,
                color="#00000088",
                offset=ft.Offset(0, 12),
            ),
            content=ft.Column(
                [
                    ft.Text("C H E S S", size=11, weight=ft.FontWeight.W_600, color=ACCENT),
                    ft.Text("Studio", size=26, weight=ft.FontWeight.W_700, color=TEXT_PRIMARY),
                    ft.Container(height=8),
                    ft.Text("Controls", size=13, weight=ft.FontWeight.W_600, color=TEXT_MUTED),
                    ft.Button(
                        "Start Game",
                        on_click=self.start_game,
                        width=228,
                        height=48,
                        style=BTN_PRIMARY_STYLE,
                    ),
                    ft.Button(
                        "New Game",
                        on_click=self.new_game,
                        width=228,
                        height=46,
                        style=BTN_SECONDARY_STYLE,
                    ),
                    ft.Button(
                        "Resign",
                        on_click=self.resign,
                        width=228,
                        height=46,
                        style=BTN_SECONDARY_STYLE,
                    ),
                    ft.Button(
                        "Offer draw",
                        on_click=self.offer_draw,
                        width=228,
                        height=46,
                        style=BTN_SECONDARY_STYLE,
                    ),
                    ft.Button(
                        "Mode: Human vs Human",
                        on_click=self.toggle_ai,
                        width=228,
                        height=46,
                        style=BTN_GHOST_STYLE,
                    ),
                    time_dd,
                    ft.Container(height=4),
                    ft.Text("Clocks", size=13, weight=ft.FontWeight.W_600, color=TEXT_MUTED),
                    clock_card,
                    ft.Container(height=4),
                    self.status,
                    ft.Container(expand=True),
                ],
                spacing=10,
                expand=True,
                tight=False,
            ),
        )

        board = self._build_board()
        board_area = ft.Container(
            content=board,
            alignment=ft.Alignment.CENTER,
        )

        self.move_history_text = ft.Text(
            "No moves yet.",
            size=14,
            color=TEXT_PRIMARY,
            font_family="Consolas",
            width=268,
            selectable=True,
        )
        move_history_scroll = ft.Column(
            [self.move_history_text],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            width=292,
        )
        move_history_panel = ft.Container(
            width=308,
            padding=24,
            bgcolor=SURFACE,
            border_radius=16,
            border=ft.Border.all(1, OUTLINE),
            shadow=ft.BoxShadow(
                blur_radius=28,
                color="#00000088",
                offset=ft.Offset(0, 12),
            ),
            content=ft.Column(
                [
                    ft.Text(
                        "Move history",
                        size=13,
                        weight=ft.FontWeight.W_600,
                        color=TEXT_MUTED,
                    ),
                    ft.Container(height=8),
                    ft.Container(
                        content=move_history_scroll,
                        padding=12,
                        bgcolor=SURFACE_RAISED,
                        border_radius=12,
                        border=ft.Border.all(1, OUTLINE),
                        expand=True,
                    ),
                ],
                expand=True,
                spacing=0,
                tight=False,
            ),
        )
        self._sync_move_history()

        main_row = ft.Row(
            [
                sidebar,
                ft.Container(width=24),
                board_area,
                ft.Container(width=24),
                move_history_panel,
            ],
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            scroll=ft.ScrollMode.AUTO,
        )

        return ft.Container(
            expand=True,
            bgcolor=PAGE_BG,
            padding=28,
            content=ft.Row(
                [
                    ft.Container(expand=True),
                    main_row,
                    ft.Container(expand=True),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            ),
        )
