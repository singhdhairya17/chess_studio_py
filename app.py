"""
Launcher — keeps `python app.py` working.

Implementation lives in the `chess_studio` package.
"""

import flet as ft

from chess_studio.runner import main

if __name__ == "__main__":
    ft.run(main)
