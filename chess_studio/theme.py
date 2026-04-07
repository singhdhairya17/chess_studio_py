"""Colors, typography tokens, and Flet control styles."""

from __future__ import annotations

import flet as ft

# Page & surfaces
PAGE_BG = "#0a0c10"
SURFACE = "#12161f"
SURFACE_RAISED = "#1a202c"
OUTLINE = "#2d3548"
TEXT_PRIMARY = "#e8eaef"
TEXT_MUTED = "#8b93a7"
ACCENT = "#d4af37"
ACCENT_SOFT = "#c9a227"
MINT_MOVE = "#5dbe9d"

# Board — stronger contrast so light/dark piece colors stay legible
LIGHT_SQ = "#d4c4a8"
DARK_SQ = "#8b6a47"
SELECTED_LIGHT = "#e8cf7a"
SELECTED_DARK = "#7a5a28"
BOARD_FRAME = "#1a1410"

# Piece fills — light army / dark army (still readable on tinted squares)
PIECE_COLOR_WHITE = "#fffef8"
PIECE_COLOR_BLACK = "#0a0a0a"

# Prefer a font that draws all chess symbols in one consistent style (Windows)
PIECE_FONT = "Segoe UI Symbol"

BTN_PRIMARY_STYLE = ft.ButtonStyle(
    color="#141008",
    bgcolor=ACCENT,
    overlay_color="#ffffff22",
    shape=ft.RoundedRectangleBorder(radius=10),
    padding=16,
)
BTN_SECONDARY_STYLE = ft.ButtonStyle(
    color=TEXT_PRIMARY,
    bgcolor=SURFACE_RAISED,
    overlay_color="#ffffff14",
    shape=ft.RoundedRectangleBorder(radius=10),
    padding=16,
)
BTN_GHOST_STYLE = ft.ButtonStyle(
    color=ACCENT,
    bgcolor="#00000000",
    side=ft.BorderSide(1, OUTLINE),
    shape=ft.RoundedRectangleBorder(radius=10),
    padding=16,
)


def apply_page_theme(page: ft.Page) -> None:
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = PAGE_BG
    page.theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=ACCENT,
            on_primary="#141008",
            surface=SURFACE,
            on_surface=TEXT_PRIMARY,
            on_surface_variant=TEXT_MUTED,
            outline=OUTLINE,
            outline_variant=OUTLINE,
        ),
        divider_color=OUTLINE,
    )
