#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MoodJar —— 桌面心情罐
======================

一个常驻桌面的玻璃罐，把你每天的心情装进去，日积月累，罐子会被你的情绪颜色
一点一点填满，成为一件只属于你的「桌面情绪艺术品」。

设计初衷
--------
移动端情绪记录 App 很多，但「桌面原生、常驻可见、用实物隐喻呈现情绪」的几乎没有。
MoodJar 把情绪可视化做成一件桌面摆件：它不弹通知、不打断你，只是安静地待在那里，
你想起来时点一下，把此刻的心情放进去。

特性
----
· 零第三方依赖，仅使用 Python 标准库（tkinter）
· 无边框、透明背景、置顶、可拖拽
· 右键选择心情 → 彩色珠子落入罐中、层层堆叠
· 数据保存在本机 JSON，不上传任何数据
· 情绪分布统计、JSON 导出、满罐自动封存

用法
----
    python main.py

交互：
    左键拖动   —— 移动罐子
    右键       —— 打开心情调色盘，点一个颜色放下心情
    双击       —— 查看情绪统计
    右键菜单   —— 统计 / 导出 / 退出

命令行：
    python main.py --reset   清空本地数据重新开始
"""

import json
import os
import sys
import time
import tkinter as tk
from collections import Counter
from datetime import date

APP_NAME = "MoodJar"
VERSION = "1.0.0"

DATA_DIR = os.path.join(os.path.expanduser("~"), ".moodjar")
HISTORY_FILE = os.path.join(DATA_DIR, "history.json")

# 透明背景使用的魔法色（Windows -transparentcolor）
TRANSPARENT = "#010203"

# 画布尺寸
W, H = 220, 300

# 罐子几何（像素坐标）
JAR_LEFT, JAR_RIGHT = 50, 170
JAR_TOP, JAR_BOTTOM = 74, 272
JAR_W = JAR_RIGHT - JAR_LEFT
JAR_H = JAR_BOTTOM - JAR_TOP

# 珠子参数
BALL_D = 20
BALL_GAP = 2
PITCH = BALL_D + BALL_GAP
COLS = JAR_W // PITCH          # 每行珠数
ROWS = JAR_H // PITCH          # 最多行数
CAPACITY = COLS * ROWS         # 满罐珠数

# 心情定义：key / 中文名 / 颜色
MOODS = [
    ("happy",     "开心", "#FFD166"),
    ("calm",      "平静", "#7FB8E6"),
    ("energetic", "元气", "#FF8C69"),
    ("excited",   "期待", "#FF6FA5"),
    ("healing",   "治愈", "#7BD0A0"),
    ("tired",     "疲惫", "#B8A8D8"),
    ("sad",       "难过", "#6E8FBF"),
    ("angry",     "生气", "#E57373"),
]
MOOD_BY_KEY = {m[0]: m for m in MOODS}

UI_BG = "#1E2430"
UI_FG = "#E8EDF4"
UI_MUTED = "#9AA7B8"
FONT = "Microsoft YaHei"


def _darken(hexcolor, factor=0.72):
    """把十六进制颜色按比例压暗，用于珠子描边。"""
    hexcolor = hexcolor.lstrip("#")
    r = int(hexcolor[0:2], 16)
    g = int(hexcolor[2:4], 16)
    b = int(hexcolor[4:6], 16)
    r = int(r * factor)
    g = int(g * factor)
    b = int(b * factor)
    return "#%02x%02x%02x" % (r, g, b)


class MoodJar:
    def __init__(self, root):
        self.root = root
        self.history = self._load()
        self.palette = None
        self._drag_offset = None
        self._anim_id = None
        self._animating = False

        root.title(APP_NAME)
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.config(bg=TRANSPARENT)
        try:
            root.attributes("-transparentcolor", TRANSPARENT)
            self._transparent = True
        except tk.TclError:
            # 非 Windows 平台降级：不透明深色背景
            root.config(bg=UI_BG)
            self._transparent = False

        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        root.geometry("%dx%d+%d+%d" % (W, H, sw - W - 40, sh - H - 90))

        bg = TRANSPARENT if self._transparent else UI_BG
        self.canvas = tk.Canvas(root, width=W, height=H, bg=bg,
                                highlightthickness=0, bd=0)
        self.canvas.pack()

        self.canvas.bind("<Button-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", self._show_menu)
        self.canvas.bind("<Double-Button-1>", lambda e: self.show_stats())
        self.canvas.bind("<Control-q>", lambda e: self._quit())

        self._draw()
        self._sparkle_loop()

    # ------------------------------------------------------------------ 数据
    def _load(self):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return [e for e in data
                        if isinstance(e, dict) and e.get("key") in MOOD_BY_KEY]
        except Exception:
            pass
        return []

    def _save(self):
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            tmp = HISTORY_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
            os.replace(tmp, HISTORY_FILE)
        except Exception:
            pass

    # ------------------------------------------------------------------ 绘制
    def _rounded(self, x1, y1, x2, y2, **kw):
        return self.canvas.create_polygon(
            x1, y1, x2, y1, x2, y2, x1, y2, smooth=True, **kw)

    def _draw(self):
        c = self.canvas
        c.delete("all")

        # 底座
        c.create_oval(JAR_LEFT + 4, JAR_BOTTOM - 2, JAR_RIGHT - 4, JAR_BOTTOM + 14,
                      fill="#C7D3DC", outline="")
        # 玻璃瓶身
        self._rounded(JAR_LEFT, JAR_TOP, JAR_RIGHT, JAR_BOTTOM,
                      fill="#DCEEF7", outline="#9FB8C8", width=2)
        # 瓶内液面（微弱的蓝色，表现玻璃厚度）
        self._rounded(JAR_LEFT + 4, JAR_TOP + 5, JAR_RIGHT - 4, JAR_BOTTOM - 4,
                      fill="#EAF6FB", outline="")
        # 高光（画在珠子后面）
        c.create_line(JAR_LEFT + 13, JAR_TOP + 12, JAR_LEFT + 13, JAR_BOTTOM - 12,
                      fill="#FFFFFF", width=4, capstyle=tk.ROUND)
        c.create_line(JAR_LEFT + 21, JAR_TOP + 10, JAR_LEFT + 21, JAR_BOTTOM - 10,
                      fill="#F4FBFF", width=2, capstyle=tk.ROUND)

        # 已落定的珠子
        for i, entry in enumerate(self.history):
            x, y = self._slot(i)
            self._ball(x, y, MOOD_BY_KEY[entry["key"]][2])

        # 金属盖
        self._lid()

    def _lid(self):
        c = self.canvas
        lx1, lx2 = JAR_LEFT - 3, JAR_RIGHT + 3
        ly1 = JAR_TOP - 20
        self._rounded(lx1, ly1, lx2, JAR_TOP, fill="#8B95A5", outline="#626B79", width=2)
        c.create_line(lx1 + 4, JAR_TOP - 8, lx2 - 4, JAR_TOP - 8,
                      fill="#AAB3C2", width=2)

    def _ball(self, x, y, color, tag=None):
        c = self.canvas
        r = BALL_D // 2
        kw = {"fill": color, "outline": _darken(color), "width": 1}
        if tag:
            kw["tags"] = tag
        c.create_oval(x - r, y - r, x + r, y + r, **kw)
        c.create_oval(x - r + 4, y - r + 4, x - r + 8, y - r + 8,
                      fill="#FFFFFF", outline="")

    def _slot(self, i):
        """第 i 颗珠子的槽位坐标（自下而上、自左向右堆叠）。"""
        row = i // COLS
        col = i % COLS
        x = JAR_LEFT + 5 + col * PITCH + BALL_D // 2
        y = JAR_BOTTOM - row * PITCH - BALL_D // 2 - 3
        return x, y

    # ------------------------------------------------------------------ 交互
    def _on_press(self, e):
        self._drag_offset = (e.x_root - self.root.winfo_x(),
                             e.y_root - self.root.winfo_y())

    def _on_drag(self, e):
        if self._drag_offset:
            nx = e.x_root - self._drag_offset[0]
            ny = e.y_root - self._drag_offset[1]
            self.root.geometry("+%d+%d" % (nx, ny))

    def _on_release(self, e):
        self._drag_offset = None

    def _show_menu(self, e):
        menu = tk.Menu(self.root, tearoff=0, bg=UI_BG, fg=UI_FG,
                       activebackground="#2A3342", activeforeground=UI_FG,
                       font=(FONT, 10))
        menu.add_command(label="记录心情…", command=self._show_palette)
        menu.add_separator()
        menu.add_command(label="情绪统计", command=self.show_stats)
        menu.add_command(label="导出历史", command=self.export_history)
        menu.add_separator()
        menu.add_command(label="退出", command=self._quit)
        try:
            menu.tk_popup(e.x_root, e.y_root)
        finally:
            menu.grab_release()

    def _quit(self):
        self._save()
        self.root.destroy()

    def _show_palette(self, e=None):
        if self.palette and self.palette.winfo_exists():
            self.palette.destroy()
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.config(bg=UI_BG)
        for i, (key, name, color) in enumerate(MOODS):
            b = tk.Button(win, text=name, bg=color, fg="#1B1F27",
                          activebackground=color, relief="flat", bd=0,
                          font=(FONT, 9, "bold"), padx=8, pady=5,
                          cursor="hand2",
                          command=lambda k=key: self._pick(k))
            b.grid(row=i // 4, column=i % 4, padx=3, pady=3)
        win.update_idletasks()
        pw = win.winfo_reqwidth()
        ph = win.winfo_reqheight()
        x = self.root.winfo_x()
        y = self.root.winfo_y() + H + 4
        x = min(x, self.root.winfo_screenwidth() - pw - 10)
        y = min(y, self.root.winfo_screenheight() - ph - 10)
        win.geometry("+%d+%d" % (max(10, x), max(10, y)))
        self.palette = win
        win.bind("<Escape>", lambda e: win.destroy())

    def _pick(self, key):
        if self.palette and self.palette.winfo_exists():
            self.palette.destroy()
        self._add_orb(key)

    # ------------------------------------------------------------------ 落珠
    def _add_orb(self, key):
        if self._animating:
            return
        if len(self.history) >= CAPACITY:
            self._archive()
        fx, fy = self._slot(len(self.history))
        color = MOOD_BY_KEY[key][2]
        self._animating = True
        start_y = JAR_TOP + 6
        speed = 2.0
        y = start_y

        def step():
            nonlocal y, speed
            y += speed
            speed += 1.0
            self.canvas.delete("falling")
            if y >= fy:
                self._ball(fx, fy, color)
                self.history.append({"key": key, "ts": time.time()})
                self._save()
                self._animating = False
                self._anim_id = None
                self._draw()
                return
            self._ball(fx, y, color, tag="falling")
            self._anim_id = self.root.after(16, step)

        step()

    # ------------------------------------------------------------------ 满罐封存
    def _archive(self):
        if not self.history:
            return
        arc = os.path.join(DATA_DIR, "archive_%s.json" % date.today().isoformat())
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(arc, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        self.history = []
        self._save()
        self._toast("罐子满啦，已封存，开启新罐 ✨")

    # ------------------------------------------------------------------ 统计
    def show_stats(self):
        total = len(self.history)
        cnt = Counter(e["key"] for e in self.history)
        today = date.today().isoformat()
        today_count = sum(
            1 for e in self.history
            if time.strftime("%Y-%m-%d", time.localtime(e.get("ts", 0))) == today)

        win = tk.Toplevel(self.root)
        win.title("情绪统计 · " + APP_NAME)
        win.attributes("-topmost", True)
        win.config(bg=UI_BG)
        win.resizable(False, False)

        tk.Label(win, text="MoodJar 情绪统计", bg=UI_BG, fg=UI_FG,
                 font=(FONT, 13, "bold")).pack(pady=(14, 2))
        sub = "共收集 %d 颗情绪 · 今天 %d 颗" % (total, today_count)
        if total:
            dom = max(cnt, key=cnt.get)
            sub += " · 常驻情绪「%s」" % MOOD_BY_KEY[dom][1]
        tk.Label(win, text=sub, bg=UI_BG, fg=UI_MUTED,
                 font=(FONT, 9)).pack(pady=(0, 10))

        for key, name, color in MOODS:
            n = cnt.get(key, 0)
            pct = (n / total * 100) if total else 0
            row = tk.Frame(win, bg=UI_BG)
            row.pack(fill="x", padx=16, pady=2)
            tk.Label(row, text=name, bg=UI_BG, fg=UI_FG, width=5,
                     anchor="w", font=(FONT, 10)).pack(side="left")
            bar = tk.Canvas(row, width=150, height=12, bg=UI_BG,
                            highlightthickness=0)
            bar.pack(side="left", padx=(6, 6))
            bar.create_rectangle(0, 0, int(150 * (pct / 100)), 12,
                                 fill=color, outline="")
            tk.Label(row, text="%d  (%.0f%%)" % (n, pct), bg=UI_BG,
                     fg=UI_MUTED, font=(FONT, 9)).pack(side="left")

        btn = tk.Button(win, text="关闭", command=win.destroy, bg="#2A3342",
                        fg=UI_FG, activebackground="#2A3342", relief="flat",
                        font=(FONT, 10), padx=16, pady=4, cursor="hand2")
        btn.pack(pady=(12, 14))

    # ------------------------------------------------------------------ 导出
    def export_history(self):
        from tkinter import filedialog, messagebox
        path = filedialog.asksaveasfilename(
            defaultextension=".json", initialfile="moodjar_history.json",
            filetypes=[("JSON", "*.json"), ("所有文件", "*.*")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
            self._toast("已导出到 " + os.path.basename(path))
        except Exception as ex:
            messagebox.showerror("导出失败", str(ex))

    # ------------------------------------------------------------------ 其他
    def _toast(self, text):
        try:
            win = tk.Toplevel(self.root)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.config(bg=UI_BG)
            tk.Label(win, text=text, bg=UI_BG, fg=UI_FG,
                     font=(FONT, 10), padx=14, pady=8).pack()
            x = self.root.winfo_x()
            y = self.root.winfo_y()
            win.geometry("+%d+%d" % (x, y + H))
            win.after(2400, win.destroy)
        except Exception:
            pass

    def _sparkle_loop(self):
        """偶尔在瓶身闪一点光，让罐子有生命感。"""
        try:
            import random
            if not self._animating:
                x = random.randint(JAR_LEFT + 20, JAR_RIGHT - 20)
                y = random.randint(JAR_TOP + 20, JAR_BOTTOM - 20)
                s = random.choice([2, 3, 4])
                tag = "sparkle"
                self.canvas.delete(tag)
                self.canvas.create_oval(x - s, y - s, x + s, y + s,
                                        fill="#FFFFFF", outline="", tags=tag)
                self.root.after(500, lambda: self.canvas.delete(tag))
        except Exception:
            pass
        self.root.after(3500, self._sparkle_loop)


def main():
    if "--reset" in sys.argv:
        try:
            os.remove(HISTORY_FILE)
            print("已清除本地数据。")
        except FileNotFoundError:
            pass
    root = tk.Tk()
    MoodJar(root)
    root.mainloop()


if __name__ == "__main__":
    main()
