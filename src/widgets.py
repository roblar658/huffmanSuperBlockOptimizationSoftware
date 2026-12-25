"""Gjenbrukbare høykontrast-komponenter med full scrolling og null tekstoverlapp."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Callable, Dict, List, Optional, Tuple

from .core import TreeNode, format_symbol


def truncate_to_width(text: str, font_obj: tkfont.Font, max_px: int) -> str:
    """Korter ned tekst med ellipsis slik at den alltid passer innenfor max_px."""
    if max_px <= 14 or font_obj.measure(text) <= max_px:
        return text
    ellipsis = "…"
    ell_w = font_obj.measure(ellipsis)
    if ell_w >= max_px:
        return ellipsis
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if font_obj.measure(text[:mid]) + ell_w <= max_px:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + ellipsis


class ScrollableFrame(tk.Frame):
    """Rullbar beholder med både vertikal og horisontal scrollbar samt smart musehjul."""

    def __init__(
        self,
        master: tk.Misc,
        theme: Dict[str, str],
        min_content_width: int = 640,
    ) -> None:
        super().__init__(master, bg=theme["bg"])
        self.theme = theme
        self.min_content_width = min_content_width
        self._last_win_w = 0
        self._pointer_inside = False

        self.canvas = tk.Canvas(
            self,
            bg=theme["bg"],
            highlightthickness=0,
            bd=0,
        )
        self.vbar = ttk.Scrollbar(
            self, orient=tk.VERTICAL, command=self.canvas.yview
        )
        self.hbar = ttk.Scrollbar(
            self, orient=tk.HORIZONTAL, command=self.canvas.xview
        )
        self.canvas.configure(
            yscrollcommand=self.vbar.set,
            xscrollcommand=self.hbar.set,
        )

        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.hbar.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.inner = tk.Frame(self.canvas, bg=theme["bg"])
        self._win_id = self.canvas.create_window(
            (0, 0), window=self.inner, anchor="nw"
        )

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.canvas.bind("<Enter>", self._on_enter)
        self.inner.bind("<Enter>", self._on_enter)

    def apply_theme(self, theme: Dict[str, str]) -> None:
        self.theme = theme
        self.configure(bg=theme["bg"])
        self.canvas.configure(bg=theme["bg"])
        self.inner.configure(bg=theme["bg"])

    def _on_inner_configure(self, _event: tk.Event) -> None:
        if not self.winfo_exists():
            return
        bbox = self.canvas.bbox("all")
        if bbox:
            cw = max(1, self.canvas.winfo_width())
            ch = max(1, self.canvas.winfo_height())
            sr_w = max(cw, bbox[2])
            sr_h = max(ch, bbox[3])
            self.canvas.configure(scrollregion=(0, 0, sr_w, sr_h))

    def _on_canvas_configure(self, event: tk.Event) -> None:
        if not self.winfo_exists():
            return
        target_w = max(event.width, self.min_content_width)
        if abs(target_w - self._last_win_w) > 2:
            self._last_win_w = target_w
            self.canvas.itemconfigure(self._win_id, width=target_w)
        self._on_inner_configure(event)

    def _on_enter(self, _event: tk.Event) -> None:
        self._pointer_inside = True
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel, add="+")
        self.canvas.bind_all("<Button-4>", self._on_linux_scroll_up, add="+")
        self.canvas.bind_all("<Button-5>", self._on_linux_scroll_down, add="+")

    def _on_leave(self, _event: tk.Event) -> None:
        self._pointer_inside = False

    def _widget_is_descendant(self, widget: Optional[tk.Misc]) -> bool:
        curr = widget
        while curr is not None:
            if curr == self:
                return True
            curr = getattr(curr, "master", None)
        return False

    def _inner_widget_handles_scroll(self, widget: Optional[tk.Misc]) -> bool:
        curr = widget
        while curr is not None and curr != self.inner and curr != self:
            if isinstance(curr, (tk.Text, ttk.Treeview, tk.Listbox)):
                try:
                    top, bot = curr.yview()
                    if top > 0.0 or bot < 1.0:
                        return True
                except tk.TclError:
                    pass
            elif isinstance(curr, tk.Canvas) and curr != self.canvas:
                return True
            curr = getattr(curr, "master", None)
        return False

    def _scroll_units(self, units: int, event_widget: Optional[tk.Misc]) -> None:
        if not self._pointer_inside or not self.winfo_exists():
            return
        if not self.winfo_ismapped():
            return
        if not self._widget_is_descendant(event_widget):
            return
        if self._inner_widget_handles_scroll(event_widget):
            return
        try:
            top, bot = self.canvas.yview()
            if top <= 0.0 and bot >= 1.0:
                return
            self.canvas.yview_scroll(units, "units")
        except tk.TclError:
            pass

    def _on_mousewheel(self, event: tk.Event) -> None:
        delta = -1 if event.delta > 0 else 1
        self._scroll_units(delta * 3, event.widget)

    def _on_linux_scroll_up(self, event: tk.Event) -> None:
        self._scroll_units(-3, event.widget)

    def _on_linux_scroll_down(self, event: tk.Event) -> None:
        self._scroll_units(3, event.widget)

    def scroll_to_top(self) -> None:
        if self.winfo_exists():
            self.canvas.yview_moveto(0.0)


class ZoomableTreeCanvas(tk.Frame):
    """Interaktivt tre-canvas med fontmålt layout som garanterer null overlapp."""

    def __init__(
        self,
        master: tk.Misc,
        theme: Dict[str, str],
        title: str = "",
        on_select: Optional[Callable[[TreeNode], None]] = None,
    ) -> None:
        super().__init__(
            master,
            bg=theme["panel"],
            highlightthickness=1,
            highlightbackground=theme["border"],
        )
        self.theme = theme
        self.on_select = on_select
        self.zoom = 1.0
        self.min_zoom = 0.58
        self.max_zoom = 2.0
        self.font_scale = 1.0

        self.roots: List[TreeNode] = []
        self.highlighted_ids: set = set()
        self.new_supernode_id: Optional[int] = None
        self.selected_node_id: Optional[int] = None
        self.hovered_node_id: Optional[int] = None
        self.node_hitboxes: Dict[int, TreeNode] = {}
        self.node_positions: Dict[int, Tuple[float, float]] = {}
        self._fit_job: Optional[str] = None

        self.header = tk.Frame(self, bg=theme["panel_alt"], padx=10, pady=6)
        self.header.pack(fill=tk.X)

        self.title_lbl = tk.Label(
            self.header,
            text=title,
            bg=theme["panel_alt"],
            fg=theme["text"],
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        self.title_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.ctrl_frame = tk.Frame(self.header, bg=theme["panel_alt"])
        self.ctrl_frame.pack(side=tk.RIGHT)

        self.lbl_zoom_pct = tk.Label(
            self.ctrl_frame,
            text="100%",
            bg=theme["panel_alt"],
            fg=theme["text_muted"],
            font=("Consolas", 9),
            width=5,
        )
        self.lbl_zoom_pct.pack(side=tk.LEFT, padx=(0, 4))

        self.btn_zoom_out = tk.Button(
            self.ctrl_frame,
            text="−",
            width=3,
            command=self.zoom_out,
            relief=tk.FLAT,
            cursor="hand2",
        )
        self.btn_zoom_out.pack(side=tk.LEFT, padx=2)
        self.btn_zoom_fit = tk.Button(
            self.ctrl_frame,
            text="Tilpass",
            command=self.fit_to_view,
            relief=tk.FLAT,
            cursor="hand2",
            padx=8,
        )
        self.btn_zoom_fit.pack(side=tk.LEFT, padx=2)
        self.btn_zoom_in = tk.Button(
            self.ctrl_frame,
            text="+",
            width=3,
            command=self.zoom_in,
            relief=tk.FLAT,
            cursor="hand2",
        )
        self.btn_zoom_in.pack(side=tk.LEFT, padx=2)

        self.body = tk.Frame(self, bg=theme["canvas_bg"])
        self.body.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(
            self.body,
            bg=theme["canvas_bg"],
            highlightthickness=0,
            cursor="fleur",
        )
        self.hbar = ttk.Scrollbar(
            self.body, orient=tk.HORIZONTAL, command=self.canvas.xview
        )
        self.vbar = ttk.Scrollbar(
            self.body, orient=tk.VERTICAL, command=self.canvas.yview
        )
        self.canvas.configure(
            xscrollcommand=self.hbar.set, yscrollcommand=self.vbar.set
        )

        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.hbar.grid(row=1, column=0, sticky="ew")
        self.body.rowconfigure(0, weight=1)
        self.body.columnconfigure(0, weight=1)

        self.info_bar = tk.Label(
            self,
            text="Pek på eller klikk en node for detaljer. Dra for å panorere, bruk mushjul for zoom.",
            bg=theme["panel_alt"],
            fg=theme["text_muted"],
            font=("Segoe UI", 9),
            anchor="w",
            padx=10,
            pady=5,
        )
        self.info_bar.pack(fill=tk.X)

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", self._on_leave)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Button-4>", lambda _e: self.zoom_in())
        self.canvas.bind("<Button-5>", lambda _e: self.zoom_out())

        self.apply_theme(theme)

    def _cancel_fit_job(self) -> None:
        if self._fit_job is not None:
            try:
                self.after_cancel(self._fit_job)
            except tk.TclError:
                pass
            self._fit_job = None

    def destroy(self) -> None:
        self._cancel_fit_job()
        super().destroy()

    def apply_theme(self, theme: Dict[str, str], font_scale: float = 1.0) -> None:
        self.theme = theme
        self.font_scale = font_scale
        self.configure(bg=theme["panel"], highlightbackground=theme["border"])
        self.header.configure(bg=theme["panel_alt"])
        self.ctrl_frame.configure(bg=theme["panel_alt"])
        self.title_lbl.configure(
            bg=theme["panel_alt"],
            fg=theme["text"],
            font=("Segoe UI", max(9, int(round(10 * font_scale))), "bold"),
        )
        self.lbl_zoom_pct.configure(
            bg=theme["panel_alt"],
            fg=theme["text_muted"],
            font=("Consolas", max(8, int(round(9 * font_scale)))),
        )
        self.body.configure(bg=theme["canvas_bg"])
        self.canvas.configure(bg=theme["canvas_bg"])
        self.info_bar.configure(
            bg=theme["panel_alt"],
            fg=theme["text_muted"],
            font=("Segoe UI", max(8, int(round(9 * font_scale)))),
        )
        for btn in (self.btn_zoom_out, self.btn_zoom_fit, self.btn_zoom_in):
            btn.configure(
                bg=theme["button_bg"],
                fg=theme["text"],
                activebackground=theme["button_active"],
                activeforeground=theme["text"],
                font=("Segoe UI", max(8, int(round(9 * font_scale))), "bold"),
            )
        self.redraw()

    def set_title(self, title: str) -> None:
        self.title_lbl.configure(text=title)

    def set_forest(
        self,
        roots: List[TreeNode],
        highlighted_ids: Optional[List[int]] = None,
        new_supernode_id: Optional[int] = None,
        auto_fit: bool = True,
    ) -> None:
        self._cancel_fit_job()
        self.roots = roots
        self.highlighted_ids = set(highlighted_ids or [])
        self.new_supernode_id = new_supernode_id
        self.selected_node_id = None
        self.hovered_node_id = None
        self.zoom = 1.0
        self.redraw()
        if auto_fit:
            self._fit_job = self.after(45, self.fit_to_view)

    def highlight_symbol(self, symbol: str) -> None:
        """Markerer og ruller til løvnoden som tilhører valgt symbol."""
        target: Optional[TreeNode] = None
        stack = list(self.roots)
        while stack:
            node = stack.pop()
            if node.is_leaf and node.symbol == symbol:
                target = node
                break
            if node.right is not None:
                stack.append(node.right)
            if node.left is not None:
                stack.append(node.left)
        if target is None:
            return
        self.selected_node_id = target.node_id
        self._show_node_info(target)
        self.redraw()
        if target.node_id in self.node_positions:
            self._center_on_point(*self.node_positions[target.node_id])

    def _center_on_point(self, px: float, py: float) -> None:
        bbox = self.canvas.bbox("all")
        if not bbox:
            return
        sr_x0, sr_y0, sr_x1, sr_y1 = (
            bbox[0] - 48,
            bbox[1] - 48,
            bbox[2] + 48,
            bbox[3] + 48,
        )
        total_w = max(1.0, sr_x1 - sr_x0)
        total_h = max(1.0, sr_y1 - sr_y0)
        vw = max(1.0, float(self.canvas.winfo_width()))
        vh = max(1.0, float(self.canvas.winfo_height()))
        fx = max(0.0, min(1.0, (px - sr_x0 - vw * 0.5) / total_w))
        fy = max(0.0, min(1.0, (py - sr_y0 - vh * 0.5) / total_h))
        self.canvas.xview_moveto(fx)
        self.canvas.yview_moveto(fy)

    def zoom_in(self) -> None:
        self.zoom = min(self.max_zoom, self.zoom * 1.15)
        self.redraw()

    def zoom_out(self) -> None:
        self.zoom = max(self.min_zoom, self.zoom / 1.15)
        self.redraw()

    def fit_to_view(self) -> None:
        self._fit_job = None
        if not self.winfo_exists() or not self.roots:
            return
        self.zoom = 1.0
        self.redraw()
        bbox = self.canvas.bbox("all")
        if not bbox:
            return
        cw = max(120, self.canvas.winfo_width() - 32)
        ch = max(120, self.canvas.winfo_height() - 32)
        bw = max(1, bbox[2] - bbox[0])
        bh = max(1, bbox[3] - bbox[1])
        scale = min(cw / bw, ch / bh, 1.1)
        self.zoom = max(self.min_zoom, min(1.45, scale))
        self.redraw()
        self.canvas.xview_moveto(0.0)
        self.canvas.yview_moveto(0.0)

    def _find_node_at(self, event_x: int, event_y: int) -> Optional[TreeNode]:
        cx = self.canvas.canvasx(event_x)
        cy = self.canvas.canvasy(event_y)
        overlapping = self.canvas.find_overlapping(cx - 2, cy - 2, cx + 2, cy + 2)
        for item_id in reversed(overlapping):
            if item_id in self.node_hitboxes:
                return self.node_hitboxes[item_id]
        return None

    def _on_press(self, event: tk.Event) -> None:
        self.canvas.scan_mark(event.x, event.y)
        node = self._find_node_at(event.x, event.y)
        if node is not None:
            self.selected_node_id = node.node_id
            self._show_node_info(node)
            self.redraw()
            if self.on_select:
                self.on_select(node)

    def _on_drag(self, event: tk.Event) -> None:
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def _on_motion(self, event: tk.Event) -> None:
        node = self._find_node_at(event.x, event.y)
        new_id = node.node_id if node is not None else None
        if new_id != self.hovered_node_id:
            self.hovered_node_id = new_id
            if node is not None:
                self.canvas.configure(cursor="hand2")
                self._show_node_info(node)
            else:
                self.canvas.configure(cursor="fleur")

    def _on_leave(self, _event: tk.Event) -> None:
        self.hovered_node_id = None
        self.canvas.configure(cursor="fleur")

    def _on_wheel(self, event: tk.Event) -> None:
        if event.delta > 0:
            self.zoom_in()
        else:
            self.zoom_out()

    def _show_node_info(self, node: TreeNode) -> None:
        if node.is_leaf and node.symbol is not None:
            kind = "Supersymbol-løv" if node.is_supersymbol else "Enkelttegn-løv"
            bpc = len(node.code) / max(1, len(node.symbol)) if node.code else 0.0
            msg = (
                f"{kind}: {format_symbol(node.symbol)}   |   Frekvens: {node.weight}   |   "
                f"Kode: {node.code or '(under bygging)'} ({len(node.code)} bit)   |   "
                f"Effektiv bit/tegn: {bpc:.2f}"
            )
        else:
            msg = (
                f"Intern SUPERNODE   |   Samlet vekt: {node.weight}   |   "
                f"Prefiks: {node.code or 'ROT'}   |   Bærer ingen symboler (garanterer prefiksfrihet)"
            )
        self.info_bar.configure(text=msg, fg=self.theme["text"])

    def _measure_metrics(
        self,
    ) -> Tuple[
        tkfont.Font, tkfont.Font, tkfont.Font, float, float, float, float, float
    ]:
        main_sz = max(8, int(round(9.5 * self.zoom * self.font_scale)))
        sub_sz = max(7, int(round(8.0 * self.zoom * self.font_scale)))
        edge_sz = max(7, int(round(8.5 * self.zoom * self.font_scale)))

        f_main = tkfont.Font(family="Consolas", size=main_sz, weight="bold")
        f_sub = tkfont.Font(family="Consolas", size=sub_sz)
        f_edge = tkfont.Font(family="Consolas", size=edge_sz, weight="bold")

        sample_w = max(
            f_main.measure("SUPERNODE"),
            f_sub.measure("w:999 | 010101"),
        )
        box_w = max(92.0 * self.zoom, float(sample_w) + 20.0)
        line_h_main = f_main.metrics("linespace")
        line_h_sub = f_sub.metrics("linespace")
        box_h = max(46.0 * self.zoom, float(line_h_main + line_h_sub) + 16.0)

        pill_r = max(8.5, float(f_edge.metrics("linespace")) * 0.56)
        leaf_spacing = box_w + max(20.0, 24.0 * self.zoom)
        level_height = box_h + (pill_r * 2.0) + max(30.0, 34.0 * self.zoom)

        return (
            f_main,
            f_sub,
            f_edge,
            box_w,
            box_h,
            pill_r,
            leaf_spacing,
            level_height,
        )

    def _compute_layout(
        self, leaf_spacing: float, level_height: float
    ) -> Dict[int, Tuple[float, float]]:
        positions: Dict[int, Tuple[float, float]] = {}
        margin_x = leaf_spacing * 0.7
        margin_y = level_height * 0.55
        leaf_cursor = 0.0

        for idx, root in enumerate(self.roots):
            if idx > 0:
                leaf_cursor += 0.65
            stack: List[Tuple[TreeNode, int, bool]] = [(root, 0, False)]
            while stack:
                node, depth, visited = stack.pop()
                if node.is_leaf:
                    x = margin_x + leaf_cursor * leaf_spacing
                    y = margin_y + depth * level_height
                    positions[node.node_id] = (x, y)
                    leaf_cursor += 1.0
                elif not visited:
                    stack.append((node, depth, True))
                    if node.right is not None:
                        stack.append((node.right, depth + 1, False))
                    if node.left is not None:
                        stack.append((node.left, depth + 1, False))
                else:
                    xs: List[float] = []
                    if node.left is not None and node.left.node_id in positions:
                        xs.append(positions[node.left.node_id][0])
                    if node.right is not None and node.right.node_id in positions:
                        xs.append(positions[node.right.node_id][0])
                    x = sum(xs) / len(xs) if xs else margin_x
                    y = margin_y + depth * level_height
                    positions[node.node_id] = (x, y)

        return positions

    def redraw(self) -> None:
        if not self.winfo_exists():
            return
        self.canvas.delete("all")
        self.node_hitboxes.clear()
        self.lbl_zoom_pct.configure(text=f"{int(round(self.zoom * 100))}%")
        if not self.roots:
            return

        (
            f_main,
            f_sub,
            f_edge,
            box_w,
            box_h,
            pill_r,
            leaf_spacing,
            level_height,
        ) = self._measure_metrics()

        positions = self._compute_layout(leaf_spacing, level_height)
        self.node_positions = positions
        t = self.theme
        inner_text_w = int(box_w - 14)

        for root in self.roots:
            edge_stack = [root]
            while edge_stack:
                node = edge_stack.pop()
                if node.is_leaf:
                    continue
                x1, y1 = positions[node.node_id]
                for bit_lbl, child in (("1", node.right), ("0", node.left)):
                    if child is None:
                        continue
                    x2, y2 = positions[child.node_id]
                    is_hi = (
                        node.node_id == self.new_supernode_id
                        and child.node_id in self.highlighted_ids
                    )
                    line_col = t["highlight_outline"] if is_hi else t["edge"]
                    line_w = 2.4 if is_hi else 1.5
                    self.canvas.create_line(
                        x1,
                        y1 + box_h * 0.5,
                        x2,
                        y2 - box_h * 0.5,
                        fill=line_col,
                        width=line_w,
                    )
                    mx = (x1 + x2) * 0.5
                    my = (y1 + y2) * 0.5
                    self.canvas.create_oval(
                        mx - pill_r,
                        my - pill_r,
                        mx + pill_r,
                        my + pill_r,
                        fill=t["edge_pill_bg"],
                        outline=line_col,
                        width=1.2,
                    )
                    self.canvas.create_text(
                        mx,
                        my,
                        text=bit_lbl,
                        fill=t["edge_pill_fg"],
                        font=f_edge,
                    )
                    edge_stack.append(child)

        for root in self.roots:
            node_stack = [root]
            while node_stack:
                node = node_stack.pop()
                x, y = positions[node.node_id]
                is_hi = node.node_id in self.highlighted_ids
                is_sel = node.node_id == self.selected_node_id

                if is_hi:
                    fill, outline, fg = (
                        t["highlight_fill"],
                        t["highlight_outline"],
                        t["highlight_fg"],
                    )
                elif node.is_leaf:
                    if node.is_supersymbol:
                        fill, outline, fg = (
                            t["super_leaf_fill"],
                            t["super_leaf_outline"],
                            t["super_leaf_fg"],
                        )
                    else:
                        fill, outline, fg = (
                            t["leaf_fill"],
                            t["leaf_outline"],
                            t["leaf_fg"],
                        )
                else:
                    fill, outline, fg = (
                        t["internal_fill"],
                        t["internal_outline"],
                        t["internal_fg"],
                    )

                if is_sel:
                    outline = t["hover_outline"]

                stroke = 2.8 if (is_hi or is_sel) else 1.6
                if node.is_leaf:
                    sym_raw = format_symbol(node.symbol or "")
                    top_txt = truncate_to_width(sym_raw, f_main, inner_text_w)
                    bot_raw = (
                        f"w:{node.weight} | {node.code}"
                        if node.code
                        else f"vekt: {node.weight}"
                    )
                    bot_txt = truncate_to_width(bot_raw, f_sub, inner_text_w)

                    rect_id = self.canvas.create_rectangle(
                        x - box_w * 0.5,
                        y - box_h * 0.5,
                        x + box_w * 0.5,
                        y + box_h * 0.5,
                        fill=fill,
                        outline=outline,
                        width=stroke,
                    )
                    t1 = self.canvas.create_text(
                        x,
                        y - box_h * 0.18,
                        text=top_txt,
                        fill=fg,
                        font=f_main,
                    )
                    t2 = self.canvas.create_text(
                        x,
                        y + box_h * 0.21,
                        text=bot_txt,
                        fill=fg,
                        font=f_sub,
                    )
                    for cid in (rect_id, t1, t2):
                        self.node_hitboxes[cid] = node
                else:
                    rad_x = box_w * 0.49
                    rad_y = box_h * 0.50
                    oval_id = self.canvas.create_oval(
                        x - rad_x,
                        y - rad_y,
                        x + rad_x,
                        y + rad_y,
                        fill=fill,
                        outline=outline,
                        width=stroke,
                    )
                    lbl_raw = (
                        "SUPERNODE"
                        if node.node_id == self.new_supernode_id
                        else "SUPER"
                    )
                    top_txt = truncate_to_width(lbl_raw, f_sub, int(box_w * 0.78))
                    bot_txt = truncate_to_width(
                        f"w:{node.weight}", f_main, int(box_w * 0.78)
                    )
                    t1 = self.canvas.create_text(
                        x,
                        y - box_h * 0.17,
                        text=top_txt,
                        fill=fg,
                        font=f_sub,
                    )
                    t2 = self.canvas.create_text(
                        x,
                        y + box_h * 0.19,
                        text=bot_txt,
                        fill=fg,
                        font=f_main,
                    )
                    for cid in (oval_id, t1, t2):
                        self.node_hitboxes[cid] = node

                    if node.right is not None:
                        node_stack.append(node.right)
                    if node.left is not None:
                        node_stack.append(node.left)

        bbox = self.canvas.bbox("all")
        if bbox:
            pad = 48
            self.canvas.configure(
                scrollregion=(
                    bbox[0] - pad,
                    bbox[1] - pad,
                    bbox[2] + pad,
                    bbox[3] + pad,
                )
            )


class ComparisonBarChart(tk.Canvas):
    """Horisontalt stolpediagram som måler all tekst slik at ingenting overlapper."""

    def __init__(self, master: tk.Misc, theme: Dict[str, str], title: str) -> None:
        super().__init__(
            master,
            bg=theme["panel"],
            highlightthickness=1,
            highlightbackground=theme["border"],
            height=245,
        )
        self.theme = theme
        self.title = title
        self.font_scale = 1.0
        self.items: List[Tuple[str, float, str, str]] = []
        self.bind("<Configure>", lambda _e: self.redraw())

    def apply_theme(self, theme: Dict[str, str], font_scale: float = 1.0) -> None:
        self.theme = theme
        self.font_scale = font_scale
        self.configure(bg=theme["panel"], highlightbackground=theme["border"])
        self.redraw()

    def set_data(self, title: str, items: List[Tuple[str, float, str, str]]) -> None:
        self.title = title
        self.items = items
        self.redraw()

    def redraw(self) -> None:
        if not self.winfo_exists():
            return
        self.delete("all")
        t = self.theme
        w = max(340, self.winfo_width())
        h = max(220, self.winfo_height())

        title_sz = max(9, int(round(10 * self.font_scale)))
        lbl_sz = max(8, int(round(9 * self.font_scale)))

        f_title = tkfont.Font(family="Segoe UI", size=title_sz, weight="bold")
        f_lbl = tkfont.Font(family="Segoe UI", size=lbl_sz)
        f_val = tkfont.Font(family="Consolas", size=lbl_sz, weight="bold")

        title_clean = truncate_to_width(self.title, f_title, w - 28)
        self.create_text(
            14,
            12,
            text=title_clean,
            anchor="nw",
            fill=t["text"],
            font=f_title,
        )
        if not self.items:
            return

        max_lbl_px = max(f_lbl.measure(lbl) for lbl, _, _, _ in self.items)
        max_val_px = max(f_val.measure(vt) for _, _, _, vt in self.items)

        left_pad = 14
        right_edge_pad = 14
        gap_lbl_bar = 10
        gap_bar_val = 10

        max_allowed_lbl = int(w * 0.40)
        max_allowed_val = int(w * 0.28)
        lbl_w = min(max_lbl_px, max_allowed_lbl)
        val_w = min(max_val_px, max_allowed_val)

        bx0 = left_pad + lbl_w + gap_lbl_bar
        bar_area_w = max(60, w - bx0 - gap_bar_val - val_w - right_edge_pad)

        top_y = 14 + f_title.metrics("linespace") + 14
        min_row_h = max(26, f_lbl.metrics("linespace") + 10)
        needed_h = int(top_y + min_row_h * len(self.items) + 14)
        if needed_h > int(self.cget("height") or 0):
            self.configure(height=needed_h)
            h = max(h, needed_h)

        avail_h = max(min_row_h * len(self.items), h - top_y - 14)
        row_h = avail_h / len(self.items)
        bar_h = min(22.0, max(12.0, row_h * 0.52))

        max_val = max(max(val for _, val, _, _ in self.items), 1.0)

        for idx, (label, val, color_key, value_text) in enumerate(self.items):
            cy = top_y + idx * row_h + row_h * 0.5
            lbl_fit = truncate_to_width(label, f_lbl, lbl_w)
            val_fit = truncate_to_width(value_text, f_val, val_w)

            self.create_text(
                bx0 - gap_lbl_bar,
                cy,
                text=lbl_fit,
                anchor="e",
                fill=t["text"],
                font=f_lbl,
            )

            bx1 = bx0 + max(3.0, (val / max_val) * bar_area_w)
            by0 = cy - bar_h * 0.5
            by1 = cy + bar_h * 0.5

            self.create_rectangle(
                bx0,
                by0,
                bx0 + bar_area_w,
                by1,
                fill=t["panel_alt"],
                outline=t["border"],
                width=1,
            )
            self.create_rectangle(
                bx0,
                by0,
                bx1,
                by1,
                fill=t.get(color_key, t["accent"]),
                outline="",
            )
            self.create_text(
                bx0 + bar_area_w + gap_bar_val,
                cy,
                text=val_fit,
                anchor="w",
                fill=t["text"],
                font=f_val,
            )


class KpiCard(tk.Frame):
    """Nøkkeltall-kort med valgfri gevinst-highlight (grønn, rød eller ingen farge)."""

    def __init__(
        self,
        master: tk.Misc,
        theme: Dict[str, str],
        accent_key: str,
        title: str,
    ) -> None:
        super().__init__(
            master,
            bg=theme["panel"],
            highlightthickness=1,
            highlightbackground=theme["border"],
        )
        self.theme = theme
        self.accent_key = accent_key
        self.font_scale = 1.0
        self.status: Optional[str] = None

        self.strip = tk.Frame(self, height=3, bg=theme[accent_key])
        self.strip.pack(fill=tk.X)

        self.inner = tk.Frame(self, bg=theme["panel"], padx=12, pady=8)
        self.inner.pack(fill=tk.BOTH, expand=True)

        self.lbl_title = tk.Label(
            self.inner,
            text=title,
            bg=theme["panel"],
            fg=theme["text_muted"],
            anchor="w",
        )
        self.lbl_title.pack(fill=tk.X)

        self.lbl_value = tk.Label(
            self.inner,
            text="—",
            bg=theme["panel"],
            fg=theme["text"],
            anchor="w",
        )
        self.lbl_value.pack(fill=tk.X, pady=(2, 1))

        self.lbl_sub = tk.Label(
            self.inner,
            text="",
            bg=theme["panel"],
            fg=theme["text_muted"],
            anchor="w",
        )
        self.lbl_sub.pack(fill=tk.X)

    def set_content(
        self, value: str, subtitle: str, status: Optional[str] = None
    ) -> None:
        self.status = status
        self.lbl_value.configure(text=value)
        self.lbl_sub.configure(text=subtitle)
        self._apply_colors()

    def _apply_colors(self) -> None:
        t = self.theme
        if self.status == "gain":
            bg = t["gain_bg"]
            fg = t["gain_fg"]
            sub_fg = t["gain_fg"]
            border = t["gain_border"]
            strip_col = t["gain_border"]
        elif self.status == "loss":
            bg = t["loss_bg"]
            fg = t["loss_fg"]
            sub_fg = t["loss_fg"]
            border = t["loss_border"]
            strip_col = t["loss_border"]
        else:
            bg = t["panel"]
            fg = t["text"]
            sub_fg = t["text_muted"]
            border = t["border"]
            strip_col = t[self.accent_key]

        self.configure(bg=bg, highlightbackground=border)
        self.strip.configure(bg=strip_col)
        self.inner.configure(bg=bg)
        self.lbl_title.configure(bg=bg, fg=sub_fg)
        self.lbl_value.configure(bg=bg, fg=fg)
        self.lbl_sub.configure(bg=bg, fg=sub_fg)

    def apply_theme(self, theme: Dict[str, str], font_scale: float = 1.0) -> None:
        self.theme = theme
        self.font_scale = font_scale
        self.lbl_title.configure(
            font=("Segoe UI", max(8, int(round(8.5 * font_scale))), "bold")
        )
        self.lbl_value.configure(
            font=("Segoe UI", max(11, int(round(12.5 * font_scale))), "bold")
        )
        self.lbl_sub.configure(
            font=("Segoe UI", max(8, int(round(8.5 * font_scale))))
        )
        self._apply_colors()


class ColorSampleDropdown(tk.Frame):
    """Nedtrekksliste for eksempler med tydelig grønn, rød eller nøytral farge per rad."""

    def __init__(
        self,
        master: tk.Misc,
        theme: Dict[str, str],
        on_select: Callable[[str], None],
    ) -> None:
        super().__init__(
            master,
            bg=theme["input_bg"],
            highlightthickness=1,
            highlightbackground=theme["border_strong"],
        )
        self.theme = theme
        self.on_select = on_select
        self.font_scale = 1.0
        self.items: List[Tuple[str, str, str]] = []
        self.selected_name: str = ""
        self.popup: Optional[tk.Toplevel] = None
        self.listbox: Optional[tk.Listbox] = None

        self.btn = tk.Button(
            self,
            text="Velg eksempel ▾",
            anchor="w",
            relief=tk.FLAT,
            padx=9,
            pady=3,
            cursor="hand2",
            command=self.toggle_popup,
        )
        self.btn.pack(fill=tk.BOTH, expand=True)

        self.apply_theme(theme)

    def destroy(self) -> None:
        self.close_popup()
        super().destroy()

    def set_items(
        self,
        items: List[Tuple[str, str, str]],
        selected_name: Optional[str] = None,
    ) -> None:
        """Oppdaterer liste av (navn, status, kort_verdi) og fargekoder knappen."""
        self.items = list(items)
        if selected_name is not None:
            self.selected_name = selected_name
        elif not self.selected_name and self.items:
            self.selected_name = self.items[0][0]
        self._update_button_display()
        if self.popup is not None and self.popup.winfo_exists():
            self._populate_listbox()

    def set_selected(self, name: str) -> None:
        self.selected_name = name
        self._update_button_display()

    def _status_colors(self, status: str) -> Tuple[str, str, str]:
        t = self.theme
        if status == "gain":
            return t["gain_bg"], t["gain_fg"], t["gain_border"]
        if status == "loss":
            return t["loss_bg"], t["loss_fg"], t["loss_border"]
        return t["neutral_bg"], t["neutral_fg"], t["border_strong"]

    def _format_row(self, name: str, status: str, detail: str) -> str:
        marker = "●" if status in ("gain", "loss") else "○"
        clean_name = name if len(name) <= 38 else name[:37] + "…"
        return f" {marker} {clean_name:<39} {detail:>8} "

    def _update_button_display(self) -> None:
        found = None
        for item in self.items:
            if item[0] == self.selected_name:
                found = item
                break
        if found is None and self.items:
            found = self.items[0]

        if found is None:
            bg, fg, bdr = self._status_colors("neutral")
            text = "Velg eksempel ▾"
        else:
            name, status, detail = found
            bg, fg, bdr = self._status_colors(status)
            short_name = name if len(name) <= 28 else name[:27] + "…"
            marker = "●" if status in ("gain", "loss") else "○"
            text = f"{marker} {short_name} ({detail})  ▾"

        self.configure(bg=bg, highlightbackground=bdr)
        self.btn.configure(
            text=text,
            bg=bg,
            fg=fg,
            activebackground=bg,
            activeforeground=fg,
        )

    def apply_theme(self, theme: Dict[str, str], font_scale: float = 1.0) -> None:
        self.theme = theme
        self.font_scale = font_scale
        self.btn.configure(
            font=("Segoe UI", max(8, int(round(9 * font_scale))), "bold")
        )
        self._update_button_display()
        if self.popup is not None and self.popup.winfo_exists():
            self._populate_listbox()

    def toggle_popup(self) -> None:
        if self.popup is not None and self.popup.winfo_exists():
            self.close_popup()
        else:
            self.open_popup()

    def close_popup(self) -> None:
        if self.popup is not None:
            try:
                if self.popup.winfo_exists():
                    self.popup.destroy()
            except tk.TclError:
                pass
            self.popup = None
            self.listbox = None

    def open_popup(self) -> None:
        self.close_popup()
        if not self.items or not self.winfo_exists():
            return

        t = self.theme
        pop = tk.Toplevel(self)
        pop.wm_overrideredirect(True)
        pop.configure(bg=t["border_strong"], padx=1, pady=1)

        inner = tk.Frame(pop, bg=t["panel"])
        inner.pack(fill=tk.BOTH, expand=True)

        # Liten fargeforklaring øverst i nedtrekkslisten
        hdr = tk.Frame(inner, bg=t["panel_alt"], padx=8, pady=4)
        hdr.pack(fill=tk.X)
        tk.Label(
            hdr,
            text="Grønn = Gevinst",
            bg=t["gain_bg"],
            fg=t["gain_fg"],
            padx=6,
            pady=1,
            font=("Segoe UI", max(8, int(round(8 * self.font_scale))), "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(
            hdr,
            text="Rød = Tap",
            bg=t["loss_bg"],
            fg=t["loss_fg"],
            padx=6,
            pady=1,
            font=("Segoe UI", max(8, int(round(8 * self.font_scale))), "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(
            hdr,
            text="Ingen farge = Nøytral",
            bg=t["neutral_bg"],
            fg=t["neutral_fg"],
            padx=6,
            pady=1,
            font=("Segoe UI", max(8, int(round(8 * self.font_scale)))),
        ).pack(side=tk.LEFT)

        list_wrap = tk.Frame(inner, bg=t["panel"])
        list_wrap.pack(fill=tk.BOTH, expand=True)

        visible_rows = min(len(self.items), 14)
        lb = tk.Listbox(
            list_wrap,
            height=visible_rows,
            width=54,
            activestyle="none",
            relief=tk.FLAT,
            borderwidth=0,
            highlightthickness=0,
            exportselection=False,
            bg=t["panel"],
            fg=t["text"],
            selectbackground=t["row_select"],
            selectforeground=t["row_select_fg"],
            font=("Consolas", max(8, int(round(9.5 * self.font_scale)))),
            cursor="hand2",
        )
        vbar = ttk.Scrollbar(list_wrap, orient=tk.VERTICAL, command=lb.yview)
        lb.configure(yscrollcommand=vbar.set)
        lb.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        if len(self.items) > visible_rows:
            vbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.popup = pop
        self.listbox = lb
        self._populate_listbox()

        lb.bind("<ButtonRelease-1>", self._on_listbox_click)
        lb.bind("<Return>", self._on_listbox_click)
        lb.bind("<Escape>", lambda _e: self.close_popup())
        pop.bind("<FocusOut>", self._on_focus_out)

        # Plasser popup pent under knappen, og hold den innenfor skjermen
        pop.update_idletasks()
        bx = self.winfo_rootx()
        by = self.winfo_rooty() + self.winfo_height() + 2
        pw = max(self.winfo_width(), pop.winfo_reqwidth())
        ph = pop.winfo_reqheight()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()

        if bx + pw > sw - 12:
            bx = max(12, sw - pw - 12)
        if by + ph > sh - 36:
            by = max(12, self.winfo_rooty() - ph - 2)

        pop.geometry(f"{pw}x{ph}+{bx}+{by}")
        pop.lift()
        lb.focus_set()

    def _populate_listbox(self) -> None:
        if self.listbox is None or not self.listbox.winfo_exists():
            return
        lb = self.listbox
        lb.delete(0, tk.END)
        selected_idx = 0
        for idx, (name, status, detail) in enumerate(self.items):
            lb.insert(tk.END, self._format_row(name, status, detail))
            bg, fg, _ = self._status_colors(status)
            lb.itemconfigure(
                idx,
                background=bg,
                foreground=fg,
                selectbackground=self.theme["row_select"],
                selectforeground=self.theme["row_select_fg"],
            )
            if name == self.selected_name:
                selected_idx = idx
        if self.items:
            lb.selection_clear(0, tk.END)
            lb.selection_set(selected_idx)
            lb.see(selected_idx)

    def _on_listbox_click(self, _event: tk.Event) -> None:
        if self.listbox is None:
            return
        sel = self.listbox.curselection()
        if sel:
            idx = int(sel[0])
            if 0 <= idx < len(self.items):
                chosen_name = self.items[idx][0]
                self.selected_name = chosen_name
                self._update_button_display()
                self.close_popup()
                self.on_select(chosen_name)

    def _on_focus_out(self, _event: tk.Event) -> None:
        self.after(60, self._check_focus_close)

    def _check_focus_close(self) -> None:
        if self.popup is None or not self.popup.winfo_exists():
            return
        try:
            focused = self.focus_get()
        except (KeyError, tk.TclError):
            focused = None
        if focused is None or (
            focused != self.popup
            and focused != self.listbox
            and getattr(focused, "master", None) != self.popup
        ):
            self.close_popup()
