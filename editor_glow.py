"""Отрисовка свечения и передача событий редактору."""

import tkinter as tk
from tkinter import font

from editor_theme import PALETTE, blend
from python_lexer import glowing_fragments


class EditorGlow:
    def __init__(self, root, editor, colors, motion, leave, cancel_hover):
        self.root = root
        self.editor = editor
        self.colors = colors
        self.motion = motion
        self.leave = leave
        self.cancel_hover = cancel_hover
        self.geometry = None
        self.widgets = []

    def draw(self, fragments, pairs, line, hit):
        width, height = self.editor.winfo_width(), self.editor.winfo_height()
        geometry = []
        if hit is not None and not self.editor.tag_ranges("sel"):
            first = int(self.editor.index("@0,0").split(".")[0])
            last = int(self.editor.index(f"@0,{height - 1}").split(".")[0])
            for row, kind, left, right, text in glowing_fragments(fragments, pairs, line, hit, first, last):
                row_info = self.editor.dlineinfo(f"{row}.0")
                if row_info is None:
                    continue
                y = max(0, row_info[1])
                start_index = self.editor.index(f"@0,{y}")
                end_index = self.editor.index(f"@{width - 1},{y}")
                start = max(left, len(self.editor.get(f"{row}.0", start_index)) - 1)
                end = min(right, len(self.editor.get(f"{row}.0", end_index)) + 1)
                glyphs = []
                for column in range(start, end):
                    index = f"{row}.0+{column}c"
                    box = self.editor.bbox(index)
                    char = text[column - left]
                    if box and not char.isspace() and box[0] >= 0 and box[1] >= 0:
                        glyphs.append((char, index, *box))
                if glyphs:
                    geometry.append((kind, row_info[1] + row_info[4], tuple(glyphs)))
        if geometry == self.geometry:
            return
        self.clear()
        self.geometry = geometry
        for kind, baseline, glyphs in geometry:
            self.paint(kind, baseline, glyphs)

    def clear(self):
        self.editor.tag_remove("glow-mask", "1.0", "end")
        for widget in self.widgets:
            widget.destroy()
        self.widgets.clear()
        self.geometry = None

    def paint(self, kind, baseline, glyphs):
        background = PALETTE["editor"]
        color = self.colors[kind]
        left, top = glyphs[0][2:4]
        _, _, last_x, _, last_width, _ = glyphs[-1]
        height = glyphs[0][5]
        face = self.editor.cget("font")
        ascent = font.Font(root=self.root, font=face).metrics("ascent")
        widget = tk.Canvas(self.editor, bg=background, highlightthickness=0,
                           borderwidth=0, takefocus=False, cursor="xterm")
        # Text.bbox already includes the editor's internal padding.
        widget.place(x=left, y=top, width=last_x + last_width - left,
                     height=height, bordermode="outside")
        for radius, opacity in ((3, .14), (2, .24), (1, .40), (0, 1)):
            ink = blend(color, background, opacity)
            shifts = ((0, 0),) if radius == 0 else (
                (-radius, 0), (radius, 0), (0, -radius), (0, radius),
                (-radius, -radius), (radius, -radius), (-radius, radius), (radius, radius),
            )
            for char, _, x, _, _, _ in glyphs:
                for dx, dy in shifts:
                    widget.create_text(x - left + dx, baseline - ascent - top + dy,
                                       text=char, font=face, fill=ink, anchor="nw")
        for _, index, *_ in glyphs:
            self.editor.tag_add("glow-mask", index, f"{index} + 1 chars")
        widget.bind("<Motion>", self.motion)
        widget.bind("<Leave>", self.leave)
        for sequence in ("<ButtonPress-1>", "<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.bind(sequence, lambda event, seq=sequence: self.forward_event(event, seq))
        self.widgets.append(widget)

    def forward_event(self, event, sequence):
        x = event.x_root - self.editor.winfo_rootx()
        y = event.y_root - self.editor.winfo_rooty()
        options = {"x": x, "y": y, "state": event.state}
        if sequence == "<MouseWheel>":
            options["delta"] = event.delta
        if sequence == "<ButtonPress-1>":
            self.cancel_hover()
            self.clear()
        self.editor.event_generate(sequence, **options)
        return "break"
