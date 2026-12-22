"""Точка запуска редактора Python."""

import tkinter as tk

from editor_app import App
from editor_theme import hide_caption_icon


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    release_icon = hide_caption_icon(window)
    try:
        window.mainloop()
    finally:
        if release_icon is not None:
            release_icon()
