"""Палитра и оформление редактора Python."""

import sys

from python_lexer import LABELS


PALETTE = {
    "editor": "#ffffff", "surface": "#eaf2fb", "border": "#c9d8ea", "text": "#182c45",
    "muted": "#53687e", "selection": "#cce4fc",
}
COLORS = dict(zip(LABELS, (
    "#8030a9", "#193d73", "#a94c08", "#08776b", "#526e57", "#9b355d", "#4263ad",
)))


def blend(color, background, opacity):
    channels = [round(opacity * int(color[i:i + 2], 16)
                      + (1 - opacity) * int(background[i:i + 2], 16))
                for i in (1, 3, 5)]
    return "#" + "".join(f"{channel:02x}" for channel in channels)


def configure_colors(root, style, gutter, editor, table, colors):
    palette = PALETTE
    root.configure(bg=palette["surface"])
    style.configure("TFrame", background=palette["surface"])
    style.configure("Toolbar.TFrame", background=palette["surface"])
    style.configure("TButton", background=palette["editor"], foreground=palette["text"],
                         padding=(9, 6), font=("Segoe UI", 10))
    style.map("TButton", background=[("active", palette["selection"])])
    style.configure("TMenubutton", background=palette["editor"], foreground=palette["text"],
                         padding=(9, 6), font=("Segoe UI", 10))
    style.configure("Inspector.TLabel", background=palette["selection"],
                         foreground=palette["text"], font=("Segoe UI", 13, "bold"))
    style.configure("Status.TLabel", background=palette["surface"], foreground=palette["muted"])
    style.configure("Inspector.Treeview", background=palette["editor"],
                         fieldbackground=palette["editor"], foreground=palette["text"],
                         rowheight=30, font=("Segoe UI", 10), bordercolor=palette["border"])
    style.configure("Inspector.Treeview.Heading", background=palette["surface"],
                         foreground=palette["text"], font=("Segoe UI", 10, "bold"))
    gutter.configure(bg=palette["surface"])
    editor.tag_configure("glow-mask", foreground=palette["editor"])
    editor.configure(bg=palette["editor"], fg=palette["text"],
                          insertbackground=palette["text"], selectbackground=palette["selection"])
    for kind, color in colors.items():
        editor.tag_configure(kind, foreground=color)
        table.tag_configure(kind, foreground=color)
        table.tag_configure("hover-" + kind, foreground=color,
                                 background=blend(color, palette["editor"], .19),
                                 font=("Segoe UI", 10, "bold"))
    editor.tag_raise("glow-mask")
    editor.tag_raise("sel")


def hide_caption_icon(window):
    if sys.platform != "win32":
        return None

    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32")
    user32.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
    user32.GetAncestor.restype = wintypes.HWND
    user32.CreateIcon.argtypes = (
        wintypes.HINSTANCE, ctypes.c_int, ctypes.c_int, wintypes.BYTE, wintypes.BYTE,
        ctypes.POINTER(wintypes.BYTE), ctypes.POINTER(wintypes.BYTE),
    )
    user32.CreateIcon.restype = wintypes.HICON
    user32.SendMessageW.argtypes = (
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    )
    user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.DestroyIcon.argtypes = (wintypes.HICON,)
    user32.DestroyIcon.restype = wintypes.BOOL

    window.update_idletasks()
    hwnd = user32.GetAncestor(window.winfo_id(), 2)  # GA_ROOT
    if not hwnd:
        return None
    # A monochrome AND mask of ones and XOR mask of zeros preserves the background.
    bitmap = wintypes.BYTE * 32
    icon = user32.CreateIcon(None, 16, 16, 1, 1, bitmap(*([255] * 32)), bitmap())
    if not icon:
        return None
    user32.SendMessageW(hwnd, 0x0080, 0, icon)  # WM_SETICON, ICON_SMALL
    return lambda: user32.DestroyIcon(icon)
