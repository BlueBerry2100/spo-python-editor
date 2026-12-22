"""Окно редактора Python, таблица разбора и работа с файлами."""

import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, ttk

from editor_glow import EditorGlow
from editor_theme import COLORS, PALETTE, configure_colors
from python_lexer import LABELS, bracket_pairs, line_fragments


EXAMPLE = (
    '# Проверка результата\n'
    'name = "Маша"\n'
    'if name:\n'
    '    score = 60  # балл\n'
    '    message = """Привет!\n'
    'Результат сохранён."""\n'
    '    print(message, score)\n'
    '    passed = (score >= 60 and name != "")\n'
)


class App:
    def __init__(self, root):
        root.title("Редактор Python")
        root.geometry("1040x630")
        root.minsize(690, 380)
        self.root = root
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.colors = COLORS.copy()
        self.job = self.refresh_job = self.pointer = self.displayed = None
        self.fragments = [[]]
        self.pairs = {}

        toolbar = ttk.Frame(root, padding=10, style="Toolbar.TFrame")
        toolbar.pack(fill="x")
        for label, command in (("Открыть", self.open), ("Сохранить как", self.save),
                               ("Пример", self.load_example)):
            ttk.Button(toolbar, text=label, command=command).pack(side="left", padx=(0, 5))
        colors = ttk.Menubutton(toolbar, text="Цвета")
        colors.pack(side="left")
        menu = tk.Menu(colors, tearoff=False)
        colors.configure(menu=menu)
        for kind, label in LABELS.items():
            menu.add_command(label=label, command=lambda category=kind: self.color(category))
        self.status = ttk.Label(root, style="Status.TLabel", padding=(10, 7))
        self.status.pack(side="bottom", fill="x")
        panes = ttk.Panedwindow(root, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=10)
        left = ttk.Frame(panes)
        panes.add(left, weight=3)
        left.columnconfigure(1, weight=1)
        left.rowconfigure(0, weight=1)
        self.gutter = tk.Canvas(left, width=47, highlightthickness=0, takefocus=False)
        self.gutter.grid(row=0, column=0, sticky="ns")
        self.editor = tk.Text(left, width=48, font=("Consolas", 14), undo=True,
                              wrap="none", padx=10, pady=7, relief="flat", highlightthickness=0)
        self.editor.grid(row=0, column=1, sticky="nsew")
        vertical = ttk.Scrollbar(left, command=self.editor.yview)
        vertical.grid(row=0, column=2, sticky="ns")
        horizontal = ttk.Scrollbar(left, orient="horizontal", command=self.editor.xview)
        horizontal.grid(row=1, column=1, sticky="ew")

        def vertical_changed(first, last):
            vertical.set(first, last)
            self.schedule_refresh()

        def horizontal_changed(first, last):
            horizontal.set(first, last)
            self.schedule_refresh()

        self.editor.configure(yscrollcommand=vertical_changed, xscrollcommand=horizontal_changed)
        right = ttk.Frame(panes, padding=(10, 0, 0, 0))
        panes.add(right, weight=2)
        self.heading = ttk.Label(right, style="Inspector.TLabel", padding=(10, 10))
        self.heading.pack(fill="x")
        table_frame = ttk.Frame(right)
        table_frame.pack(fill="both", expand=True, pady=(6, 0))
        self.table = ttk.Treeview(table_frame, columns=("text", "kind"), show="headings",
                                  selectmode="none", style="Inspector.Treeview")
        self.table.heading("text", text="Фрагмент", anchor="w")
        self.table.heading("kind", text="Категория", anchor="w")
        self.table.column("text", width=133, minwidth=80)
        self.table.column("kind", width=147, minwidth=115)
        scroll = ttk.Scrollbar(table_frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)

        self.editor.bind("<<Modified>>", self.changed)
        self.editor.bind("<Motion>", self.motion)
        self.editor.bind("<Leave>", self.leave)
        for event in ("<Configure>", "<KeyRelease>", "<ButtonRelease-1>"):
            self.editor.bind(event, self.schedule_refresh)
        self.glow = EditorGlow(root, self.editor, self.colors, self.motion,
                               self.leave, self.cancel_hover)
        self.apply_colors()
        self.load_example()

    def apply_colors(self):
        configure_colors(self.root, self.style, self.gutter, self.editor, self.table, self.colors)
        self.glow.geometry = None
        self.displayed = None
        self.schedule_refresh()

    def changed(self, event):
        if self.editor.edit_modified():
            self.editor.edit_modified(False)
            if self.job is not None:
                self.editor.after_cancel(self.job)
            self.job = self.editor.after(70, self.highlight)

    def highlight(self):
        if self.job is not None:
            self.editor.after_cancel(self.job)
            self.job = None
        source = self.editor.get("1.0", "end-1c")
        self.fragments = line_fragments(source)
        self.pairs = bracket_pairs(self.fragments)
        for kind in LABELS:
            self.editor.tag_remove(kind, "1.0", "end")
        for line, fragments in enumerate(self.fragments, 1):
            for kind, left, right, _ in fragments:
                self.editor.tag_add(kind, f"{line}.0+{left}c", f"{line}.0+{right}c")
        self.displayed = None
        self.schedule_refresh()

    def schedule_refresh(self, event=None):
        if self.refresh_job is None:
            self.refresh_job = self.editor.after_idle(self.refresh)

    def motion(self, event):
        if event.state & 0x0100:
            self.pointer = None
        else:
            self.pointer = (event.x_root - self.editor.winfo_rootx(),
                            event.y_root - self.editor.winfo_rooty())
        self.schedule_refresh()

    def leave(self, event):
        self.editor.after_idle(self.check_pointer)

    def check_pointer(self):
        x, y = self.editor.winfo_pointerxy()
        x -= self.editor.winfo_rootx()
        y -= self.editor.winfo_rooty()
        if not (0 <= x < self.editor.winfo_width() and 0 <= y < self.editor.winfo_height()):
            self.pointer = None
            self.schedule_refresh()

    def refresh(self):
        self.refresh_job = None
        line = int(self.editor.index("insert").split(".")[0])
        hit = None
        if self.pointer is not None:
            x, y = self.pointer
            index = self.editor.index(f"@{x},{y}")
            row = self.editor.dlineinfo(index)
            if row and row[1] <= y < row[1] + row[3]:
                line = int(index.split(".")[0])
                box = self.editor.bbox(index)
                if box and box[0] <= x < box[0] + box[2]:
                    column = len(self.editor.get(f"{line}.0", index))
                    if line <= len(self.fragments):
                        hit = next((i for i, (_, left, right, _) in enumerate(self.fragments[line-1])
                                    if left <= column < right), None)
        self.draw_numbers(line)
        if self.job is None and (line, hit) != self.displayed:
            self.show_line(line, hit)
        self.glow.draw(self.fragments, self.pairs, line, hit if self.job is None else None)

    def draw_numbers(self, active):
        self.gutter.delete("all")
        index = self.editor.index("@0,0 linestart")
        while (info := self.editor.dlineinfo(index)) is not None:
            number = int(index.split(".")[0])
            self.gutter.create_text(37, info[1] + info[3] / 2, text=str(number), anchor="e",
                                    fill=PALETTE["text" if number == active else "muted"],
                                    font=("Consolas", 12, "bold" if number == active else "normal"))
            next_index = self.editor.index(f"{index}+1line")
            if next_index == index or self.editor.compare(next_index, ">=", "end"):
                break
            index = next_index

    def show_line(self, line, hit):
        self.displayed = line, hit
        self.heading.configure(text=f"Разбор строки {line}")
        self.table.delete(*self.table.get_children())
        fragments = self.fragments[line - 1] if line <= len(self.fragments) else ()
        for i, (kind, left, right, text) in enumerate(fragments):
            tag = "hover-" + kind if i == hit else kind
            row = self.table.insert("", "end", values=(text, LABELS[kind]), tags=(tag,))
            if i == hit:
                self.table.see(row)

    def cancel_hover(self):
        self.pointer = None

    def color(self, kind):
        colors = self.colors
        _, color = colorchooser.askcolor(colors[kind], title=LABELS[kind], parent=self.root)
        if color:
            colors[kind] = color
            self.apply_colors()

    def replace_source(self, source):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", source)
        self.editor.edit_reset()
        self.editor.edit_modified(False)
        self.editor.mark_set("insert", "1.0")
        self.editor.xview_moveto(0)
        self.editor.yview_moveto(0)
        self.highlight()

    def load_example(self):
        current = self.editor.get("1.0", "end-1c")
        if current and current != EXAMPLE:
            from tkinter import messagebox
            if not messagebox.askyesno("Загрузить пример", "Заменить текущий текст примером?",
                                       parent=self.root):
                return
        self.replace_source(EXAMPLE)
        self.status.configure(text="Наведите мышь на фрагмент кода, чтобы увидеть его категорию.")

    def open(self):
        path = filedialog.askopenfilename(filetypes=[("Python", "*.py"), ("Все файлы", "*.*")])
        if path:
            try:
                self.replace_source(Path(path).read_text(encoding="utf-8-sig"))
                self.status.configure(text=f"Открыт {Path(path).name}")
            except (OSError, UnicodeError) as error:
                self.status.configure(text=str(error))

    def save(self):
        path = filedialog.asksaveasfilename(defaultextension=".py")
        if path:
            try:
                Path(path).write_text(self.editor.get("1.0", "end-1c"), encoding="utf-8")
                self.status.configure(text=f"Сохранён {Path(path).name}")
            except (OSError, UnicodeError) as error:
                self.status.configure(text=str(error))
