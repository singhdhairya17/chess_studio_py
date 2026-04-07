"""Window sizing, theme, and app bootstrap."""

from __future__ import annotations

import flet as ft

from chess_studio.game import ChessApp
from chess_studio.theme import apply_page_theme


def main(page: ft.Page):
    page.title = "Chess Studio"
    apply_page_theme(page)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.window.width = 1280
    page.window.height = 760
    page.window.min_width = 1180
    page.window.min_height = 640

    app = ChessApp(page)

    def _on_exit(_):
        app.shutdown()

    page.on_disconnect = _on_exit
    page.on_close = _on_exit

    page.add(app.build())
    page.run_task(app.timer_loop)


if __name__ == "__main__":
    ft.run(main)
