"""Hovedvindu i Tkinter for visualisering av prefiksfri supernode-komprimering."""

from __future__ import annotations

import sys
import tkinter as tk
from collections import Counter
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, scrolledtext, ttk
from typing import Dict, List, Optional

if __name__ == "__main__" and __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "src"

from .core import (
    MAX_LUT_K,
    MAX_MERGES_LIMIT,
    MIN_LUT_K,
    AnalysisBundle,
    CodingResult,
    SampleEvaluation,
    analyze_text,
    build_text_report,
    classify_gain,
    evaluate_sample_quick,
    find_optimal_merges,
    format_symbol,
    safe_tk_text,
)
from .themes import SAMPLE_TEXTS, THEMES, THEME_ORDER
from .widgets import ColorSampleDropdown, ComparisonBarChart, KpiCard, ScrollableFrame, ZoomableTreeCanvas


class SupernodeVisualizerApp(tk.Tk):
    """Brukervennlig, rullbar og krasjsikker visualisering av supernoder vs. Huffman."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Prefiksfri Supernode-komprimering — Visualisering & Sammenligning")

        # Tilpass oppstartsvindu til skjermstørrelsen slik at ingenting faller utenfor
        sw = max(900, self.winfo_screenwidth())
        sh = max(620, self.winfo_screenheight())
        init_w = min(1360, sw - 48)
        init_h = min(880, sh - 80)
        self.geometry(f"{init_w}x{init_h}")
        self.minsize(820, 540)

        self.theme_idx = 0
        self.theme = THEMES[THEME_ORDER[self.theme_idx]]
        self.large_font = False
        self.font_scale = 1.0
        self.input_collapsed = False

        self.bundle: Optional[AnalysisBundle] = None
        self.sample_evals: List[SampleEvaluation] = []

        self.merges_var = tk.IntVar(value=10)
        self.merges_spin_var = tk.StringVar(value="10")
        self.lut_k_var = tk.IntVar(value=3)
        self.sample_var = tk.StringVar(value=next(iter(SAMPLE_TEXTS.keys())))
        self.gain_metric_var = tk.StringVar(value="total")

        self.tree_view_mode = tk.StringVar(value="both")
        self.step_mode = tk.StringVar(value="block")
        self.step_speed_var = tk.StringVar(value="Normal")
        self.step_idx = 0
        self.step_slider_var = tk.IntVar(value=0)
        self._updating_step_slider = False
        self.playing = False
        self.play_job: Optional[str] = None
        self._debounce_job: Optional[str] = None
        self._fit_trees_job: Optional[str] = None

        self.lut_source_mode = tk.StringVar(value="block")
        self.lut_selected_tid = 0
        self.lut_sim_idx = 0
        self._updating_trace_sel = False
        self._initialized = False
        self._ov_compact_layout: Optional[bool] = None

        self.style = ttk.Style(self)
        self.style.theme_use("clam")

        self._build_ui()
        self._apply_theme()

        self.bind("<Control-Return>", lambda _e: self.run_analysis())
        self.bind("<Control-t>", lambda _e: self.cycle_theme())
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.run_analysis()
        self._initialized = True

    def report_callback_exception(self, exc, val, tb) -> None:
        """Fanger uventede hendelsesfeil og viser en ryddig melding uten krasj."""
        try:
            messagebox.showerror(
                "Uventet feil håndtert",
                f"En operasjon kunne ikke fullføres ({exc.__name__}):\n{val}",
            )
        except tk.TclError:
            pass

    def _on_close(self) -> None:
        if hasattr(self, "sample_dropdown"):
            self.sample_dropdown.close_popup()
        self._stop_playback()
        for job_attr in ("_debounce_job", "_fit_trees_job"):
            job = getattr(self, job_attr, None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except tk.TclError:
                    pass
                setattr(self, job_attr, None)
        self.destroy()

    def _font(self, family: str, base_size: int, weight: str = "normal") -> tuple:
        sz = max(8, int(round(base_size * self.font_scale)))
        return (family, sz, weight) if weight != "normal" else (family, sz)

    @staticmethod
    def _bind_auto_wrap(label: tk.Label, pad: int = 24) -> None:
        """Oppdaterer wraplength dynamisk slik at tekst aldri klippes eller overlapper."""
        last_wrap = [0]

        def _on_resize(event: tk.Event) -> None:
            new_wrap = max(200, event.width - pad)
            if abs(last_wrap[0] - new_wrap) > 6:
                last_wrap[0] = new_wrap
                label.configure(wraplength=new_wrap)

        label.bind("<Configure>", _on_resize)

    def _build_ui(self) -> None:
        # Toppmeny med tittel og tilgjengelighetskontroller
        self.top_bar = tk.Frame(self, padx=14, pady=8)
        self.top_bar.pack(fill=tk.X)

        self.title_box = tk.Frame(self.top_bar)
        self.title_box.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.lbl_app_title = tk.Label(
            self.title_box,
            text="Prefiksfri Supernode-komprimering vs. Vanlig Huffman",
            anchor="w",
        )
        self.lbl_app_title.pack(fill=tk.X)

        self.lbl_app_sub = tk.Label(
            self.title_box,
            text="Blokk-supernoder, bunn-opp Huffman-supernoder og flate dekoder-supernoder — fullt rullbar visning",
            anchor="w",
        )
        self.lbl_app_sub.pack(fill=tk.X)

        self.top_actions = tk.Frame(self.top_bar)
        self.top_actions.pack(side=tk.RIGHT, padx=(10, 0))

        self.lbl_status_badge = tk.Label(
            self.top_actions,
            text="Tapsfri kontroll: klar",
            padx=9,
            pady=4,
        )
        self.lbl_status_badge.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_toggle_input = tk.Button(
            self.top_actions,
            text="Skjul tekstfelt",
            command=self.toggle_input_panel,
            relief=tk.FLAT,
            padx=9,
            pady=4,
            cursor="hand2",
        )
        self.btn_toggle_input.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_font = tk.Button(
            self.top_actions,
            text="Stor skrift: AV",
            command=self.toggle_font_size,
            relief=tk.FLAT,
            padx=9,
            pady=4,
            cursor="hand2",
        )
        self.btn_font.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_theme = tk.Button(
            self.top_actions,
            text="Tema: Lys ren",
            command=self.cycle_theme,
            relief=tk.FLAT,
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self.btn_theme.pack(side=tk.LEFT)

        # Inndatapanel og parametere (kan skjules for maks arbeidsflate)
        self.input_panel = tk.Frame(self, padx=12, pady=8, highlightthickness=1)
        self.input_panel.pack(fill=tk.X, padx=14, pady=(0, 8))

        self.left_in = tk.Frame(self.input_panel)
        self.left_in.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 14))

        self.in_header = tk.Frame(self.left_in)
        self.in_header.pack(fill=tk.X, pady=(0, 5))

        self.lbl_input = tk.Label(
            self.in_header, text="Tekst (Ctrl+Enter):"
        )
        self.lbl_input.pack(side=tk.LEFT)

        self.lbl_char_count = tk.Label(self.in_header, text="")
        self.lbl_char_count.pack(side=tk.LEFT, padx=(8, 0))

        self.lbl_live_gain = tk.Label(
            self.in_header,
            text="",
            padx=8,
            pady=2,
            highlightthickness=1,
        )
        self.lbl_live_gain.pack(side=tk.LEFT, padx=(10, 0))

        self.btn_load_file = tk.Button(
            self.in_header,
            text="Åpne fil…",
            command=self.load_text_file,
            relief=tk.FLAT,
            padx=8,
            pady=2,
            cursor="hand2",
        )
        self.btn_load_file.pack(side=tk.RIGHT, padx=(6, 0))

        self.btn_open_examples = tk.Button(
            self.in_header,
            text="Alle eksempler",
            command=self.open_examples_tab,
            relief=tk.FLAT,
            padx=8,
            pady=2,
            cursor="hand2",
        )
        self.btn_open_examples.pack(side=tk.RIGHT, padx=(6, 0))

        self.sample_dropdown = ColorSampleDropdown(
            self.in_header,
            self.theme,
            on_select=self._on_sample_selected,
        )
        self.sample_dropdown.pack(side=tk.RIGHT)

        self.lbl_sample = tk.Label(self.in_header, text="Eksempel:")
        self.lbl_sample.pack(side=tk.RIGHT, padx=(0, 5))

        self.txt_input = scrolledtext.ScrolledText(
            self.left_in,
            height=4,
            wrap=tk.WORD,
            relief=tk.FLAT,
            borderwidth=1,
            padx=8,
            pady=6,
        )
        self.txt_input.pack(fill=tk.BOTH, expand=True)
        self.txt_input.insert("1.0", SAMPLE_TEXTS[self.sample_var.get()])
        self.txt_input.bind("<KeyRelease>", self._update_char_counter)

        self.right_ctrl = tk.Frame(self.input_panel, width=320)
        self.right_ctrl.pack(side=tk.RIGHT, fill=tk.Y)

        self.row_m = tk.Frame(self.right_ctrl)
        self.row_m.pack(fill=tk.X, pady=(0, 2))
        self.lbl_merges = tk.Label(
            self.row_m, text=f"Sammenslåinger (0–{MAX_MERGES_LIMIT}):"
        )
        self.lbl_merges.pack(side=tk.LEFT)
        self.spin_merges = tk.Spinbox(
            self.row_m,
            from_=0,
            to=MAX_MERGES_LIMIT,
            textvariable=self.merges_spin_var,
            width=5,
            justify=tk.CENTER,
            relief=tk.FLAT,
            highlightthickness=1,
            command=self._on_spin_merges_step,
        )
        self.spin_merges.pack(side=tk.RIGHT)
        self.spin_merges.bind("<Return>", self._on_spin_merges_commit)
        self.spin_merges.bind("<FocusOut>", self._on_spin_merges_commit)
        self.lbl_merges_used = tk.Label(self.row_m, text="", padx=6)
        self.lbl_merges_used.pack(side=tk.RIGHT)

        self.scale_merges = tk.Scale(
            self.right_ctrl,
            from_=0,
            to=MAX_MERGES_LIMIT,
            orient=tk.HORIZONTAL,
            variable=self.merges_var,
            showvalue=False,
            highlightthickness=0,
            bd=0,
            command=self._on_scale_merges_move,
        )
        self.scale_merges.pack(fill=tk.X)

        self.row_k = tk.Frame(self.right_ctrl)
        self.row_k.pack(fill=tk.X, pady=(5, 2))
        self.lbl_lut_k = tk.Label(
            self.row_k, text="Dekoder-supernode (k bits):"
        )
        self.lbl_lut_k.pack(side=tk.LEFT)
        self.lbl_lut_k_val = tk.Label(
            self.row_k, textvariable=self.lut_k_var, padx=6, pady=1
        )
        self.lbl_lut_k_val.pack(side=tk.RIGHT)

        self.scale_lut_k = tk.Scale(
            self.right_ctrl,
            from_=MIN_LUT_K,
            to=MAX_LUT_K,
            orient=tk.HORIZONTAL,
            variable=self.lut_k_var,
            showvalue=False,
            highlightthickness=0,
            bd=0,
            command=self._schedule_live_update,
        )
        self.scale_lut_k.pack(fill=tk.X)

        self.btn_row = tk.Frame(self.right_ctrl)
        self.btn_row.pack(fill=tk.X, pady=(6, 0))

        self.btn_analyze = tk.Button(
            self.btn_row,
            text="Analyser nå",
            command=self.run_analysis,
            relief=tk.FLAT,
            padx=12,
            pady=5,
            cursor="hand2",
        )
        self.btn_analyze.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

        self.btn_auto_opt = tk.Button(
            self.btn_row,
            text="Auto-optimaliser",
            command=self.auto_optimize_merges,
            relief=tk.FLAT,
            padx=10,
            pady=5,
            cursor="hand2",
        )
        self.btn_auto_opt.pack(side=tk.RIGHT)

        # Hovedfaner
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 12))

        self.tab_overview = tk.Frame(self.notebook)
        self.tab_examples = tk.Frame(self.notebook)
        self.tab_trees = tk.Frame(self.notebook)
        self.tab_steps = tk.Frame(self.notebook)
        self.tab_lut = tk.Frame(self.notebook)

        self.notebook.add(self.tab_overview, text="  1. Oversikt & Fordeler  ")
        self.notebook.add(self.tab_examples, text="  2. Eksempler (gevinst)  ")
        self.notebook.add(self.tab_trees, text="  3. Kodingstrær  ")
        self.notebook.add(self.tab_steps, text="  4. Steg-for-steg  ")
        self.notebook.add(self.tab_lut, text="  5. Dekoder-supernode (LUT)  ")

        self._build_overview_tab()
        self._build_examples_tab()
        self._build_trees_tab()
        self._build_steps_tab()
        self._build_lut_tab()
        self._update_char_counter()

    def _build_overview_tab(self) -> None:
        # Hele oversiktsfanen ligger i en ScrollableFrame slik at ALT kan scrolles
        self.ov_scroll = ScrollableFrame(
            self.tab_overview, self.theme, min_content_width=760
        )
        self.ov_scroll.pack(fill=tk.BOTH, expand=True)

        self.ov_top = tk.Frame(self.ov_scroll.inner, padx=12, pady=10)
        self.ov_top.pack(fill=tk.BOTH, expand=True)

        # Fargeforklaring for gevinst-highlight øverst
        self.ov_legend_bar = tk.Frame(self.ov_top)
        self.ov_legend_bar.pack(fill=tk.X, pady=(0, 8))

        self.lbl_ov_legend_title = tk.Label(
            self.ov_legend_bar, text="Fargekode for gevinst mot vanlig Huffman:"
        )
        self.lbl_ov_legend_title.pack(side=tk.LEFT, padx=(0, 10))

        self.ov_gain_legend = []
        for lbl, bg_k, fg_k, bdr_k in (
            ("Grønn = Gevinst (spart bits)", "gain_bg", "gain_fg", "gain_border"),
            ("Rød = Tap (ordbok-overhead)", "loss_bg", "loss_fg", "loss_border"),
            ("Ingen farge = Nøytral (likt)", "neutral_bg", "neutral_fg", "neutral_border"),
        ):
            pill = tk.Label(
                self.ov_legend_bar,
                text=lbl,
                padx=8,
                pady=2,
                highlightthickness=1,
            )
            pill.pack(side=tk.LEFT, padx=(0, 8))
            self.ov_gain_legend.append((pill, bg_k, fg_k, bdr_k))

        # Nøkkeltall-kort i responsivt rutenett
        self.kpi_row = tk.Frame(self.ov_top)
        self.kpi_row.pack(fill=tk.X, pady=(0, 10))

        self.kpi_payload = KpiCard(
            self.kpi_row,
            self.theme,
            "kpi_accent_a",
            "REN BITSTRØM (VS. VANLIG HUFFMAN)",
        )
        self.kpi_total = KpiCard(
            self.kpi_row,
            self.theme,
            "kpi_accent_a",
            "TOTALSTØRRELSE INKL. ORDBOK",
        )
        self.kpi_bpc = KpiCard(
            self.kpi_row,
            self.theme,
            "kpi_accent_c",
            "EFFEKTIV BIT PER TEGN",
        )
        self.kpi_speed = KpiCard(
            self.kpi_row,
            self.theme,
            "kpi_accent_b",
            "DEKODER-SUPERNODE (FÆRRE OPPSLAG)",
        )
        self.kpi_cards = [
            self.kpi_payload,
            self.kpi_total,
            self.kpi_bpc,
            self.kpi_speed,
        ]

        # Nøkkeltall-tabell med rullefelt
        self.cmp_wrap = tk.Frame(self.ov_top)
        self.cmp_wrap.pack(fill=tk.X, pady=(0, 12))

        cols = ("metode", "payload", "bpc", "spart", "total", "steg", "struktur")
        self.cmp_tree = ttk.Treeview(
            self.cmp_wrap, columns=cols, show="headings", height=6
        )
        headings = {
            "metode": "Metode",
            "payload": "Bitstrøm (payload)",
            "bpc": "Bit / tegn",
            "spart": "Spart vs. rå",
            "total": "Inkl. ordbok",
            "steg": "Dekodingsarbeid",
            "struktur": "Tre- / tabellstruktur",
        }
        widths = {
            "metode": 225,
            "payload": 120,
            "bpc": 88,
            "spart": 105,
            "total": 120,
            "steg": 135,
            "struktur": 245,
        }
        for c in cols:
            self.cmp_tree.heading(c, text=headings[c])
            self.cmp_tree.column(
                c,
                width=widths[c],
                minwidth=75,
                stretch=(c in ("metode", "struktur")),
                anchor="w" if c in ("metode", "struktur") else "center",
            )
        cmp_hscroll = ttk.Scrollbar(
            self.cmp_wrap, orient=tk.HORIZONTAL, command=self.cmp_tree.xview
        )
        self.cmp_tree.configure(xscrollcommand=cmp_hscroll.set)
        self.cmp_tree.pack(fill=tk.X)
        cmp_hscroll.pack(fill=tk.X)

        # Stolpediagrammer (responsivt side-om-side eller stablet)
        self.charts_frame = tk.Frame(self.ov_top)
        self.charts_frame.pack(fill=tk.X, pady=(0, 12))

        self.chart_bits = ComparisonBarChart(
            self.charts_frame,
            self.theme,
            "Komprimeringsstørrelse i bits (lavere er bedre)",
        )
        self.chart_ops = ComparisonBarChart(
            self.charts_frame,
            self.theme,
            "Dekodingsarbeid i oppslag (lavere er raskere)",
        )

        # Bunnseksjon med vurdering og rapporteksport
        self.insight_hdr = tk.Frame(self.ov_top)
        self.insight_hdr.pack(fill=tk.X)

        self.lbl_insight_title = tk.Label(
            self.insight_hdr,
            text="Oppsummering av komprimeringsfordeler på denne teksten:",
            anchor="w",
        )
        self.lbl_insight_title.pack(side=tk.LEFT)

        self.btn_export = tk.Button(
            self.insight_hdr,
            text="Eksporter rapport (.txt)",
            command=self.export_report,
            relief=tk.FLAT,
            padx=10,
            pady=3,
            cursor="hand2",
        )
        self.btn_export.pack(side=tk.RIGHT)

        self.txt_insight = scrolledtext.ScrolledText(
            self.ov_top,
            height=6,
            wrap=tk.WORD,
            relief=tk.FLAT,
            state=tk.DISABLED,
            padx=10,
            pady=8,
        )
        self.txt_insight.pack(fill=tk.X, pady=(4, 6))

        self.ov_scroll.canvas.bind(
            "<Configure>", self._on_overview_resize, add="+"
        )
        self._layout_overview_responsive(compact=False)

    def _on_overview_resize(self, event: tk.Event) -> None:
        compact = event.width < 1040
        if compact != self._ov_compact_layout:
            self._layout_overview_responsive(compact)

    def _layout_overview_responsive(self, compact: bool) -> None:
        self._ov_compact_layout = compact
        for card in self.kpi_cards:
            card.grid_forget()
        for col in range(4):
            self.kpi_row.columnconfigure(col, weight=0)

        if compact:
            for col in range(2):
                self.kpi_row.columnconfigure(col, weight=1, uniform="kpi")
            for idx, card in enumerate(self.kpi_cards):
                r, c = divmod(idx, 2)
                card.grid(
                    row=r,
                    column=c,
                    sticky="nsew",
                    padx=(0 if c == 0 else 8, 0),
                    pady=(0 if r == 0 else 8, 0),
                )
        else:
            for col in range(4):
                self.kpi_row.columnconfigure(col, weight=1, uniform="kpi")
            for idx, card in enumerate(self.kpi_cards):
                card.grid(
                    row=0,
                    column=idx,
                    sticky="nsew",
                    padx=(0 if idx == 0 else 8, 0),
                )

        self.chart_bits.grid_forget()
        self.chart_ops.grid_forget()
        self.charts_frame.columnconfigure(0, weight=1)
        if compact:
            self.charts_frame.columnconfigure(1, weight=0)
            self.chart_bits.grid(row=0, column=0, sticky="ew", pady=(0, 10))
            self.chart_ops.grid(row=1, column=0, sticky="ew")
        else:
            self.charts_frame.columnconfigure(0, weight=1, uniform="ch")
            self.charts_frame.columnconfigure(1, weight=1, uniform="ch")
            self.chart_bits.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
            self.chart_ops.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

    def _build_examples_tab(self) -> None:
        """Dedikert, rullbar oversikt over alle eksempeltekster med grønn/rød/nøytral highlight."""
        self.ex_scroll = ScrollableFrame(
            self.tab_examples, self.theme, min_content_width=760
        )
        self.ex_scroll.pack(fill=tk.BOTH, expand=True)

        self.ex_body = tk.Frame(self.ex_scroll.inner, padx=12, pady=10)
        self.ex_body.pack(fill=tk.BOTH, expand=True)

        self.ex_top = tk.Frame(self.ex_body)
        self.ex_top.pack(fill=tk.X, pady=(0, 8))

        self.lbl_ex_title = tk.Label(
            self.ex_top,
            text="Alle eksempeltekster sammenlignet ved nåværende antall sammenslåinger:",
            anchor="w",
        )
        self.lbl_ex_title.pack(side=tk.LEFT)

        self.ex_metric_box = tk.Frame(self.ex_top)
        self.ex_metric_box.pack(side=tk.RIGHT)

        self.lbl_ex_metric = tk.Label(self.ex_metric_box, text="Highlight basert på:")
        self.lbl_ex_metric.pack(side=tk.LEFT, padx=(0, 6))

        self.ex_metric_radios: List[tk.Radiobutton] = []
        for lbl, val in (
            ("Total (inkl. ordbok)", "total"),
            ("Ren bitstrøm (payload)", "payload"),
        ):
            rb = tk.Radiobutton(
                self.ex_metric_box,
                text=lbl,
                value=val,
                variable=self.gain_metric_var,
                command=self._on_gain_metric_change,
                cursor="hand2",
            )
            rb.pack(side=tk.LEFT, padx=4)
            self.ex_metric_radios.append(rb)

        # Fargeforklaring + opptelling av grønn / rød / nøytral
        self.ex_legend = tk.Frame(self.ex_body)
        self.ex_legend.pack(fill=tk.X, pady=(0, 8))

        self.lbl_ex_cnt_gain = tk.Label(
            self.ex_legend, text="Gevinst: 0", padx=9, pady=3, highlightthickness=1
        )
        self.lbl_ex_cnt_gain.pack(side=tk.LEFT, padx=(0, 8))

        self.lbl_ex_cnt_loss = tk.Label(
            self.ex_legend, text="Tap: 0", padx=9, pady=3, highlightthickness=1
        )
        self.lbl_ex_cnt_loss.pack(side=tk.LEFT, padx=(0, 8))

        self.lbl_ex_cnt_neutral = tk.Label(
            self.ex_legend, text="Ingen farge (nøytral): 0", padx=9, pady=3, highlightthickness=1
        )
        self.lbl_ex_cnt_neutral.pack(side=tk.LEFT, padx=(0, 12))

        self.lbl_ex_hint = tk.Label(
            self.ex_legend,
            text="Klikk en rad for forhåndsvisning · Dobbeltklikk eller bruk knappen for å åpne i analysen",
            anchor="w",
        )
        self.lbl_ex_hint.pack(side=tk.LEFT)

        # Fargekodet tabell over alle eksempler
        self.ex_table_wrap = tk.Frame(self.ex_body)
        self.ex_table_wrap.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        ex_cols = (
            "navn",
            "tegn",
            "std_tot",
            "blk_tot",
            "pay_diff",
            "tot_diff",
            "status",
        )
        self.ex_tree = ttk.Treeview(
            self.ex_table_wrap,
            columns=ex_cols,
            show="headings",
            height=len(SAMPLE_TEXTS),
        )
        ex_headings = {
            "navn": "Eksempeltekst",
            "tegn": "Tegn",
            "std_tot": "Vanlig (totalt)",
            "blk_tot": "Blokk (totalt)",
            "pay_diff": "Ren bitstrøm",
            "tot_diff": "Total (inkl. ordbok)",
            "status": "Vurdering",
        }
        ex_widths = {
            "navn": 270,
            "tegn": 65,
            "std_tot": 110,
            "blk_tot": 110,
            "pay_diff": 135,
            "tot_diff": 145,
            "status": 145,
        }
        for c in ex_cols:
            self.ex_tree.heading(c, text=ex_headings[c])
            self.ex_tree.column(
                c,
                width=ex_widths[c],
                minwidth=60,
                stretch=(c == "navn"),
                anchor="w" if c == "navn" else "center",
            )
        ex_vscroll = ttk.Scrollbar(
            self.ex_table_wrap, orient=tk.VERTICAL, command=self.ex_tree.yview
        )
        ex_hscroll = ttk.Scrollbar(
            self.ex_table_wrap, orient=tk.HORIZONTAL, command=self.ex_tree.xview
        )
        self.ex_tree.configure(
            yscrollcommand=ex_vscroll.set, xscrollcommand=ex_hscroll.set
        )
        self.ex_tree.grid(row=0, column=0, sticky="nsew")
        ex_vscroll.grid(row=0, column=1, sticky="ns")
        ex_hscroll.grid(row=1, column=0, sticky="ew")
        self.ex_table_wrap.rowconfigure(0, weight=1)
        self.ex_table_wrap.columnconfigure(0, weight=1)

        self.ex_tree.bind("<<TreeviewSelect>>", self._on_example_row_select)
        self.ex_tree.bind("<Double-1>", self._on_example_row_activate)

        # Forhåndsvisning av valgt eksempel + lasteknapp
        self.ex_preview_hdr = tk.Frame(self.ex_body)
        self.ex_preview_hdr.pack(fill=tk.X, pady=(0, 4))

        self.lbl_ex_preview = tk.Label(
            self.ex_preview_hdr, text="Forhåndsvisning av valgt eksempel:", anchor="w"
        )
        self.lbl_ex_preview.pack(side=tk.LEFT)

        self.btn_load_selected_ex = tk.Button(
            self.ex_preview_hdr,
            text="Bruk dette eksemplet i analysen →",
            command=self.load_selected_example_from_table,
            relief=tk.FLAT,
            padx=12,
            pady=4,
            cursor="hand2",
        )
        self.btn_load_selected_ex.pack(side=tk.RIGHT)

        self.txt_ex_preview = scrolledtext.ScrolledText(
            self.ex_body,
            height=4,
            wrap=tk.WORD,
            relief=tk.FLAT,
            state=tk.DISABLED,
            padx=8,
            pady=6,
        )
        self.txt_ex_preview.pack(fill=tk.X, pady=(0, 6))

    def _build_trees_tab(self) -> None:
        self.trees_bar = tk.Frame(self.tab_trees, padx=12, pady=8)
        self.trees_bar.pack(fill=tk.X)

        self.lbl_tree_mode = tk.Label(self.trees_bar, text="Visning:")
        self.lbl_tree_mode.pack(side=tk.LEFT, padx=(0, 8))

        self.tree_mode_radios: List[tk.Radiobutton] = []
        for text, val in (
            ("Begge side om side", "both"),
            ("Kun vanlig Huffman", "standard"),
            ("Kun blokk-supernoder", "block"),
        ):
            rb = tk.Radiobutton(
                self.trees_bar,
                text=text,
                value=val,
                variable=self.tree_view_mode,
                command=self._update_tree_layout,
                cursor="hand2",
            )
            rb.pack(side=tk.LEFT, padx=6)
            self.tree_mode_radios.append(rb)

        self.legend_frame = tk.Frame(self.trees_bar)
        self.legend_frame.pack(side=tk.RIGHT)
        self.legend_items = []
        for lbl, key in (
            ("Enkelttegn-løv", "leaf_outline"),
            ("Supersymbol-løv", "super_leaf_outline"),
            ("Intern supernode", "internal_outline"),
        ):
            box = tk.Frame(self.legend_frame)
            box.pack(side=tk.LEFT, padx=8)
            swatch = tk.Label(box, text="  ", width=2)
            swatch.pack(side=tk.LEFT, padx=(0, 5))
            ltxt = tk.Label(box, text=lbl)
            ltxt.pack(side=tk.LEFT)
            self.legend_items.append((box, swatch, ltxt, key))

        self.tree_split = tk.PanedWindow(
            self.tab_trees, orient=tk.VERTICAL, sashwidth=6
        )
        self.tree_split.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))

        self.trees_container = tk.Frame(self.tree_split)
        self.canvas_std = ZoomableTreeCanvas(
            self.trees_container, self.theme, "Vanlig Huffman (enkelttegn i løv)"
        )
        self.canvas_blk = ZoomableTreeCanvas(
            self.trees_container,
            self.theme,
            "Blokk-supernoder (grupperte supersymboler i løv)",
        )
        self.tree_split.add(self.trees_container, minsize=180)

        self.trees_bottom = tk.Frame(self.tree_split, padx=6, pady=6)
        self.left_tok = tk.Frame(self.trees_bottom)
        self.left_tok.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        self.lbl_tok_title = tk.Label(
            self.left_tok,
            text="Oppdeling i blokk-supernoder (markert bakgrunn = supersymbol):",
            anchor="w",
        )
        self.lbl_tok_title.pack(fill=tk.X)

        self.txt_tokens = scrolledtext.ScrolledText(
            self.left_tok,
            height=4,
            wrap=tk.WORD,
            relief=tk.FLAT,
            state=tk.DISABLED,
            padx=8,
            pady=6,
        )
        self.txt_tokens.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        self.right_codes = tk.Frame(self.trees_bottom, width=420)
        self.right_codes.pack(side=tk.RIGHT, fill=tk.BOTH)

        self.lbl_codes_title = tk.Label(
            self.right_codes,
            text="Kodetabell (klikk en rad for å finne noden i treet):",
            anchor="w",
        )
        self.lbl_codes_title.pack(fill=tk.X)

        self.code_tree_wrap = tk.Frame(self.right_codes)
        self.code_tree_wrap.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        self.code_tree = ttk.Treeview(
            self.code_tree_wrap,
            columns=("sym", "type", "freq", "code", "bpc"),
            show="headings",
            height=4,
        )
        for c, h, w in (
            ("sym", "Symbol", 90),
            ("type", "Type", 90),
            ("freq", "Frekv.", 52),
            ("code", "Kodeord", 105),
            ("bpc", "Bit/tegn", 65),
        ):
            self.code_tree.heading(c, text=h)
            self.code_tree.column(c, width=w, minwidth=46, anchor="center")
        code_scroll = ttk.Scrollbar(
            self.code_tree_wrap, orient=tk.VERTICAL, command=self.code_tree.yview
        )
        self.code_tree.configure(yscrollcommand=code_scroll.set)
        self.code_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        code_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.code_tree.bind("<<TreeviewSelect>>", self._on_code_row_selected)
        self._code_row_to_symbol: Dict[str, str] = {}

        self.tree_split.add(self.trees_bottom, minsize=120)
        self._update_tree_layout()

    def _build_steps_tab(self) -> None:
        self.steps_ctrl = tk.Frame(self.tab_steps, padx=12, pady=8)
        self.steps_ctrl.pack(fill=tk.X)

        self.lbl_step_src = tk.Label(self.steps_ctrl, text="Byggeprosess for:")
        self.lbl_step_src.pack(side=tk.LEFT, padx=(0, 6))

        self.step_radios: List[tk.Radiobutton] = []
        for lbl, val in (("Blokk-supernoder", "block"), ("Vanlig Huffman", "standard")):
            rb = tk.Radiobutton(
                self.steps_ctrl,
                text=lbl,
                value=val,
                variable=self.step_mode,
                command=self._reset_steps,
                cursor="hand2",
            )
            rb.pack(side=tk.LEFT, padx=4)
            self.step_radios.append(rb)

        self.steps_nav = tk.Frame(self.steps_ctrl)
        self.steps_nav.pack(side=tk.RIGHT)

        self.lbl_speed = tk.Label(self.steps_nav, text="Tempo:")
        self.lbl_speed.pack(side=tk.LEFT, padx=(0, 4))

        self.speed_combo = ttk.Combobox(
            self.steps_nav,
            textvariable=self.step_speed_var,
            values=["Langsom", "Normal", "Rask"],
            state="readonly",
            width=9,
        )
        self.speed_combo.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_step_first = tk.Button(
            self.steps_nav,
            text="⏮ Start",
            command=self.step_first,
            relief=tk.FLAT,
            padx=7,
            pady=4,
            cursor="hand2",
        )
        self.btn_step_prev = tk.Button(
            self.steps_nav,
            text="◀ Forrige",
            command=self.step_prev,
            relief=tk.FLAT,
            padx=7,
            pady=4,
            cursor="hand2",
        )
        self.btn_step_play = tk.Button(
            self.steps_nav,
            text="▶ Spill av",
            command=self.step_toggle_play,
            relief=tk.FLAT,
            padx=9,
            pady=4,
            cursor="hand2",
        )
        self.btn_step_next = tk.Button(
            self.steps_nav,
            text="Neste ▶",
            command=self.step_next,
            relief=tk.FLAT,
            padx=7,
            pady=4,
            cursor="hand2",
        )
        self.btn_step_last = tk.Button(
            self.steps_nav,
            text="Slutt ⏭",
            command=self.step_last,
            relief=tk.FLAT,
            padx=7,
            pady=4,
            cursor="hand2",
        )
        for b in (
            self.btn_step_first,
            self.btn_step_prev,
            self.btn_step_play,
            self.btn_step_next,
            self.btn_step_last,
        ):
            b.pack(side=tk.LEFT, padx=2)

        self.step_slider_row = tk.Frame(self.tab_steps, padx=12)
        self.step_slider_row.pack(fill=tk.X, pady=(0, 4))

        self.lbl_step_pos = tk.Label(
            self.step_slider_row, text="Steg 1 / 1", width=14, anchor="w"
        )
        self.lbl_step_pos.pack(side=tk.LEFT)

        self.scale_step = tk.Scale(
            self.step_slider_row,
            from_=0,
            to=0,
            orient=tk.HORIZONTAL,
            variable=self.step_slider_var,
            showvalue=False,
            highlightthickness=0,
            bd=0,
            command=self._on_step_slider_move,
        )
        self.scale_step.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.step_banner = tk.Label(
            self.tab_steps,
            text="",
            anchor="w",
            padx=12,
            pady=7,
            justify=tk.LEFT,
        )
        self.step_banner.pack(fill=tk.X, padx=12, pady=(0, 8))
        self._bind_auto_wrap(self.step_banner)

        self.canvas_steps = ZoomableTreeCanvas(
            self.tab_steps,
            self.theme,
            "Bunn-opp konstruksjon av interne supernoder (uthevet = aktiv sammenslåing)",
        )
        self.canvas_steps.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))

    def _build_lut_tab(self) -> None:
        self.lut_ctrl = tk.Frame(self.tab_lut, padx=12, pady=8)
        self.lut_ctrl.pack(fill=tk.X)

        self.lbl_lut_src = tk.Label(self.lut_ctrl, text="Tabell fra:")
        self.lbl_lut_src.pack(side=tk.LEFT, padx=(0, 6))

        self.lut_radios: List[tk.Radiobutton] = []
        for lbl, val in (("Blokk-supernoder", "block"), ("Vanlig Huffman", "standard")):
            rb = tk.Radiobutton(
                self.lut_ctrl,
                text=lbl,
                value=val,
                variable=self.lut_source_mode,
                command=self._refresh_lut_tab,
                cursor="hand2",
            )
            rb.pack(side=tk.LEFT, padx=4)
            self.lut_radios.append(rb)

        self.lbl_lut_table_sel = tk.Label(self.lut_ctrl, text="Tabell:")
        self.lbl_lut_table_sel.pack(side=tk.LEFT, padx=(14, 6))

        self.lut_table_var = tk.StringVar()
        self.lut_table_combo = ttk.Combobox(
            self.lut_ctrl,
            textvariable=self.lut_table_var,
            state="readonly",
            width=24,
        )
        self.lut_table_combo.pack(side=tk.LEFT)
        self.lut_table_combo.bind("<<ComboboxSelected>>", self._on_lut_table_selected)

        self.lbl_lut_summary = tk.Label(self.lut_ctrl, text="", anchor="e")
        self.lbl_lut_summary.pack(side=tk.RIGHT)

        self.lut_body = tk.PanedWindow(
            self.tab_lut, orient=tk.HORIZONTAL, sashwidth=6
        )
        self.lut_body.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))

        # Venstre side: selve oppslagstabellen med vertikal og horisontal scroll
        self.lut_left = tk.Frame(self.lut_body)
        self.lbl_lut_left = tk.Label(
            self.lut_left,
            text="Flatt supernode-oppslag (leser k bits i én operasjon):",
            anchor="w",
        )
        self.lbl_lut_left.pack(fill=tk.X, pady=(0, 4))

        self.lut_tree_wrap = tk.Frame(self.lut_left)
        self.lut_tree_wrap.pack(fill=tk.BOTH, expand=True)

        lut_cols = ("bits", "type", "res", "used", "rest")
        self.lut_tree = ttk.Treeview(
            self.lut_tree_wrap, columns=lut_cols, show="headings", height=16
        )
        for c, h, w in (
            ("bits", "Leste k bits", 90),
            ("type", "Type", 120),
            ("res", "Resultat / hopp", 155),
            ("used", "Brukte", 68),
            ("rest", "Restbits", 78),
        ):
            self.lut_tree.heading(c, text=h)
            self.lut_tree.column(
                c, width=w, minwidth=55, stretch=(c == "res"), anchor="center"
            )

        lut_vscroll = ttk.Scrollbar(
            self.lut_tree_wrap, orient=tk.VERTICAL, command=self.lut_tree.yview
        )
        lut_hscroll = ttk.Scrollbar(
            self.lut_tree_wrap, orient=tk.HORIZONTAL, command=self.lut_tree.xview
        )
        self.lut_tree.configure(
            yscrollcommand=lut_vscroll.set, xscrollcommand=lut_hscroll.set
        )
        self.lut_tree.grid(row=0, column=0, sticky="nsew")
        lut_vscroll.grid(row=0, column=1, sticky="ns")
        lut_hscroll.grid(row=1, column=0, sticky="ew")
        self.lut_tree_wrap.rowconfigure(0, weight=1)
        self.lut_tree_wrap.columnconfigure(0, weight=1)
        self.lut_body.add(self.lut_left, minsize=340)

        # Høyre side: pakket i ScrollableFrame slik at alt alltid kan scrolles
        self.lut_right_scroll = ScrollableFrame(
            self.lut_body, self.theme, min_content_width=380
        )
        self.lut_right = tk.Frame(self.lut_right_scroll.inner, padx=10, pady=2)
        self.lut_right.pack(fill=tk.BOTH, expand=True)

        self.lut_sim_bar = tk.Frame(self.lut_right)
        self.lut_sim_bar.pack(fill=tk.X, pady=(0, 6))

        self.lbl_lut_sim = tk.Label(
            self.lut_sim_bar, text="Interaktiv flerbitt-dekoder:", anchor="w"
        )
        self.lbl_lut_sim.pack(side=tk.LEFT)

        self.btn_lut_reset = tk.Button(
            self.lut_sim_bar,
            text="⏮ Start",
            command=self.lut_sim_reset,
            relief=tk.FLAT,
            padx=7,
            pady=3,
            cursor="hand2",
        )
        self.btn_lut_prev = tk.Button(
            self.lut_sim_bar,
            text="◀ Forrige",
            command=self.lut_sim_prev,
            relief=tk.FLAT,
            padx=7,
            pady=3,
            cursor="hand2",
        )
        self.btn_lut_next = tk.Button(
            self.lut_sim_bar,
            text="Neste ▶",
            command=self.lut_sim_next,
            relief=tk.FLAT,
            padx=9,
            pady=3,
            cursor="hand2",
        )
        for b in (self.btn_lut_next, self.btn_lut_prev, self.btn_lut_reset):
            b.pack(side=tk.RIGHT, padx=2)

        self.lbl_lut_action = tk.Label(
            self.lut_right,
            text="",
            anchor="w",
            padx=10,
            pady=7,
            justify=tk.LEFT,
        )
        self.lbl_lut_action.pack(fill=tk.X, pady=(0, 8))
        self._bind_auto_wrap(self.lbl_lut_action)

        self.lbl_bitstream = tk.Label(
            self.lut_right,
            text="Bitstrøm (markert = aktivt k-bits vindu som leses nå):",
            anchor="w",
        )
        self.lbl_bitstream.pack(fill=tk.X)

        self.txt_bitstream = scrolledtext.ScrolledText(
            self.lut_right,
            height=4,
            wrap=tk.CHAR,
            relief=tk.FLAT,
            state=tk.DISABLED,
            padx=8,
            pady=6,
        )
        self.txt_bitstream.pack(fill=tk.X, pady=(3, 8))

        self.lbl_decoded_live = tk.Label(
            self.lut_right, text="Dekodet tekst så langt:", anchor="w"
        )
        self.lbl_decoded_live.pack(fill=tk.X)

        self.txt_decoded_live = scrolledtext.ScrolledText(
            self.lut_right,
            height=4,
            wrap=tk.WORD,
            relief=tk.FLAT,
            state=tk.DISABLED,
            padx=8,
            pady=6,
        )
        self.txt_decoded_live.pack(fill=tk.X, pady=(3, 8))

        self.lbl_trace_log = tk.Label(
            self.lut_right, text="Oppslagslogg (klikk en rad for å hoppe dit):", anchor="w"
        )
        self.lbl_trace_log.pack(fill=tk.X)

        self.trace_wrap = tk.Frame(self.lut_right)
        self.trace_wrap.pack(fill=tk.BOTH, expand=True, pady=(3, 6))

        self.trace_tree = ttk.Treeview(
            self.trace_wrap,
            columns=("nr", "tab", "win", "handling"),
            show="headings",
            height=8,
        )
        for c, h, w in (
            ("nr", "#", 45),
            ("tab", "Tabell", 58),
            ("win", "Vindu", 70),
            ("handling", "Handling", 270),
        ):
            self.trace_tree.heading(c, text=h)
            self.trace_tree.column(
                c,
                width=w,
                minwidth=42,
                stretch=(c == "handling"),
                anchor="w" if c == "handling" else "center",
            )
        trace_scroll = ttk.Scrollbar(
            self.trace_wrap, orient=tk.VERTICAL, command=self.trace_tree.yview
        )
        self.trace_tree.configure(yscrollcommand=trace_scroll.set)
        self.trace_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        trace_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.trace_tree.bind("<<TreeviewSelect>>", self._on_trace_row_click)

        self.lut_body.add(self.lut_right_scroll, minsize=360)

    def _apply_theme(self) -> None:
        t = self.theme
        self.configure(bg=t["bg"])

        tv_font = tkfont.Font(
            family="Consolas", size=max(8, int(round(9 * self.font_scale)))
        )
        row_h = max(24, tv_font.metrics("linespace") + 10)

        self.style.configure(
            "TNotebook", background=t["bg"], borderwidth=0, tabmargins=[2, 4, 2, 0]
        )
        self.style.configure(
            "TNotebook.Tab",
            background=t["button_bg"],
            foreground=t["text"],
            padding=[12, 6],
            font=self._font("Segoe UI", 9, "bold"),
        )
        self.style.map(
            "TNotebook.Tab",
            background=[("selected", t["accent"])],
            foreground=[("selected", t["accent_fg"])],
        )
        self.style.configure(
            "Treeview",
            background=t["panel"],
            foreground=t["text"],
            fieldbackground=t["panel"],
            rowheight=row_h,
            font=self._font("Consolas", 9),
            bordercolor=t["border"],
        )
        self.style.configure(
            "Treeview.Heading",
            background=t["panel_alt"],
            foreground=t["text"],
            font=self._font("Segoe UI", 9, "bold"),
            relief="flat",
        )
        def _fixed_tv_map(option: str):
            return [
                elm
                for elm in self.style.map("Treeview", query_opt=option)
                if elm[:2] != ("!disabled", "!selected")
            ]

        self.style.map(
            "Treeview",
            background=[("selected", t["row_select"])]
            + [e for e in _fixed_tv_map("background") if e[0] != "selected"],
            foreground=[("selected", t["row_select_fg"])]
            + [e for e in _fixed_tv_map("foreground") if e[0] != "selected"],
        )
        self.style.configure(
            "TCombobox",
            fieldbackground=t["input_bg"],
            background=t["button_bg"],
            foreground=t["text"],
            arrowcolor=t["text"],
        )

        # Farge-tags for gevinst / tap / ingen farge i tabeller
        for tv in (self.cmp_tree, self.ex_tree):
            tv.tag_configure("gain", background=t["gain_bg"], foreground=t["gain_fg"])
            tv.tag_configure("loss", background=t["loss_bg"], foreground=t["loss_fg"])
            tv.tag_configure("neutral", background=t["neutral_bg"], foreground=t["neutral_fg"])

        for sf in (self.ov_scroll, self.ex_scroll, self.lut_right_scroll):
            sf.apply_theme(t)

        for fr in (
            self.top_bar,
            self.title_box,
            self.top_actions,
            self.tab_overview,
            self.ov_top,
            self.ov_legend_bar,
            self.kpi_row,
            self.cmp_wrap,
            self.charts_frame,
            self.insight_hdr,
            self.tab_examples,
            self.ex_body,
            self.ex_top,
            self.ex_metric_box,
            self.ex_legend,
            self.ex_table_wrap,
            self.ex_preview_hdr,
            self.tab_trees,
            self.trees_bar,
            self.legend_frame,
            self.trees_container,
            self.trees_bottom,
            self.left_tok,
            self.right_codes,
            self.code_tree_wrap,
            self.tab_steps,
            self.steps_ctrl,
            self.steps_nav,
            self.step_slider_row,
            self.tab_lut,
            self.lut_ctrl,
            self.lut_left,
            self.lut_tree_wrap,
            self.lut_right,
            self.lut_sim_bar,
            self.trace_wrap,
        ):
            fr.configure(bg=t["bg"])

        for fr in (
            self.input_panel,
            self.left_in,
            self.in_header,
            self.right_ctrl,
            self.row_m,
            self.row_k,
            self.btn_row,
        ):
            fr.configure(bg=t["panel"])
        self.input_panel.configure(highlightbackground=t["border"])

        for pw in (self.tree_split, self.lut_body):
            pw.configure(bg=t["border"])

        self.lbl_app_title.configure(
            bg=t["bg"], fg=t["text"], font=self._font("Segoe UI", 13, "bold")
        )
        self.lbl_app_sub.configure(
            bg=t["bg"], fg=t["text_muted"], font=self._font("Segoe UI", 9)
        )
        self.lbl_status_badge.configure(
            bg=t["ok_bg"], fg=t["ok_fg"], font=self._font("Segoe UI", 9, "bold")
        )
        self.lbl_char_count.configure(
            bg=t["panel"], fg=t["text_muted"], font=self._font("Consolas", 9)
        )

        # Fargeforklaring i Oversikt og Eksempler
        for pill, bg_k, fg_k, bdr_k in self.ov_gain_legend:
            pill.configure(
                bg=t[bg_k],
                fg=t[fg_k],
                highlightbackground=t[bdr_k],
                font=self._font("Segoe UI", 8, "bold"),
            )
        self.lbl_ex_cnt_gain.configure(
            bg=t["gain_bg"],
            fg=t["gain_fg"],
            highlightbackground=t["gain_border"],
            font=self._font("Segoe UI", 9, "bold"),
        )
        self.lbl_ex_cnt_loss.configure(
            bg=t["loss_bg"],
            fg=t["loss_fg"],
            highlightbackground=t["loss_border"],
            font=self._font("Segoe UI", 9, "bold"),
        )
        self.lbl_ex_cnt_neutral.configure(
            bg=t["neutral_bg"],
            fg=t["neutral_fg"],
            highlightbackground=t["neutral_border"],
            font=self._font("Segoe UI", 9, "bold"),
        )

        for lbl, bg_key, bold in (
            (self.lbl_input, "panel", True),
            (self.lbl_sample, "panel", False),
            (self.lbl_merges, "panel", True),
            (self.lbl_lut_k, "panel", True),
            (self.lbl_ov_legend_title, "bg", True),
            (self.lbl_insight_title, "bg", True),
            (self.lbl_ex_title, "bg", True),
            (self.lbl_ex_metric, "bg", True),
            (self.lbl_ex_hint, "bg", False),
            (self.lbl_ex_preview, "bg", True),
            (self.lbl_tree_mode, "bg", True),
            (self.lbl_tok_title, "bg", True),
            (self.lbl_codes_title, "bg", True),
            (self.lbl_step_src, "bg", True),
            (self.lbl_speed, "bg", False),
            (self.lbl_step_pos, "bg", True),
            (self.lbl_lut_src, "bg", True),
            (self.lbl_lut_table_sel, "bg", True),
            (self.lbl_lut_summary, "bg", True),
            (self.lbl_lut_left, "bg", True),
            (self.lbl_lut_sim, "bg", True),
            (self.lbl_bitstream, "bg", True),
            (self.lbl_decoded_live, "bg", True),
            (self.lbl_trace_log, "bg", True),
        ):
            lbl.configure(
                bg=t[bg_key],
                fg=t["text"] if bold else t["text_muted"],
                font=self._font("Segoe UI", 9, "bold" if bold else "normal"),
            )

        self.lbl_lut_k_val.configure(
            bg=t["panel_alt"],
            fg=t["text"],
            font=self._font("Consolas", 9, "bold"),
        )
        self.lbl_merges_used.configure(
            bg=t["panel"],
            fg=t["text_muted"],
            font=self._font("Consolas", 8),
        )
        self.spin_merges.configure(
            bg=t["input_bg"],
            fg=t["text"],
            buttonbackground=t["button_bg"],
            insertbackground=t["accent"],
            highlightbackground=t["border_strong"],
            highlightcolor=t["accent"],
            font=self._font("Consolas", 9, "bold"),
        )
        self.sample_dropdown.apply_theme(t, self.font_scale)

        self.step_banner.configure(
            bg=t["panel"],
            fg=t["text"],
            highlightthickness=1,
            highlightbackground=t["border"],
            font=self._font("Segoe UI", 10, "bold"),
        )
        self.lbl_lut_action.configure(
            bg=t["panel"],
            fg=t["text"],
            highlightthickness=1,
            highlightbackground=t["border"],
            font=self._font("Segoe UI", 9, "bold"),
        )

        for box, swatch, ltxt, key in self.legend_items:
            box.configure(bg=t["bg"])
            swatch.configure(bg=t[key])
            ltxt.configure(bg=t["bg"], fg=t["text"], font=self._font("Segoe UI", 9))

        for rb in (
            self.tree_mode_radios
            + self.step_radios
            + self.lut_radios
            + self.ex_metric_radios
        ):
            rb.configure(
                bg=t["bg"],
                fg=t["text"],
                activebackground=t["bg"],
                activeforeground=t["text"],
                selectcolor=t["panel"],
                font=self._font("Segoe UI", 9),
            )

        self.btn_analyze.configure(
            bg=t["accent"],
            fg=t["accent_fg"],
            activebackground=t["accent_hover"],
            activeforeground=t["accent_fg"],
            font=self._font("Segoe UI", 9, "bold"),
        )
        self.btn_load_selected_ex.configure(
            bg=t["accent"],
            fg=t["accent_fg"],
            activebackground=t["accent_hover"],
            activeforeground=t["accent_fg"],
            font=self._font("Segoe UI", 9, "bold"),
        )
        for btn in (
            self.btn_theme,
            self.btn_font,
            self.btn_toggle_input,
            self.btn_load_file,
            self.btn_open_examples,
            self.btn_auto_opt,
            self.btn_export,
            self.btn_step_first,
            self.btn_step_prev,
            self.btn_step_play,
            self.btn_step_next,
            self.btn_step_last,
            self.btn_lut_reset,
            self.btn_lut_prev,
            self.btn_lut_next,
        ):
            btn.configure(
                bg=t["button_bg"],
                fg=t["text"],
                activebackground=t["button_active"],
                activeforeground=t["text"],
                font=self._font("Segoe UI", 9, "bold"),
            )

        self.btn_theme.configure(text=f"Tema: {t['name']}")
        self.btn_font.configure(
            text="Stor skrift: PÅ" if self.large_font else "Stor skrift: AV"
        )
        self.btn_toggle_input.configure(
            text="Vis tekstfelt" if self.input_collapsed else "Skjul tekstfelt"
        )

        for sc, bg_k in (
            (self.scale_merges, "panel"),
            (self.scale_lut_k, "panel"),
            (self.scale_step, "bg"),
        ):
            sc.configure(
                bg=t[bg_k],
                troughcolor=t["panel_alt"],
                activebackground=t["accent"],
                fg=t["text"],
            )

        for txt, fam, sz in (
            (self.txt_input, "Consolas", 10),
            (self.txt_insight, "Segoe UI", 10),
            (self.txt_ex_preview, "Consolas", 10),
            (self.txt_tokens, "Consolas", 10),
            (self.txt_bitstream, "Consolas", 10),
            (self.txt_decoded_live, "Consolas", 10),
        ):
            txt.configure(
                bg=t["input_bg"],
                fg=t["text"],
                insertbackground=t["accent"],
                highlightthickness=1,
                highlightbackground=t["border"],
                font=self._font(fam, sz),
            )

        self.txt_tokens.tag_configure(
            "super",
            background=t["tag_super_bg"],
            foreground=t["tag_super_fg"],
            font=self._font("Consolas", 10, "bold"),
        )
        self.txt_tokens.tag_configure(
            "single",
            background=t["tag_char_bg"],
            foreground=t["tag_char_fg"],
            font=self._font("Consolas", 10),
        )
        self.txt_bitstream.tag_configure("done", foreground=t["bit_done_fg"])
        self.txt_bitstream.tag_configure(
            "window",
            background=t["bit_win_bg"],
            foreground=t["bit_win_fg"],
            font=self._font("Consolas", 10, "bold"),
        )
        self.txt_bitstream.tag_configure("rest", foreground=t["bit_rest_fg"])

        for card in self.kpi_cards:
            card.apply_theme(t, self.font_scale)
        for canvas in (self.canvas_std, self.canvas_blk, self.canvas_steps):
            canvas.apply_theme(t, self.font_scale)
        for chart in (self.chart_bits, self.chart_ops):
            chart.apply_theme(t, self.font_scale)

        self._update_live_gain_badge()

    def toggle_input_panel(self) -> None:
        self.input_collapsed = not self.input_collapsed
        if self.input_collapsed:
            self.input_panel.pack_forget()
            self.btn_toggle_input.configure(text="Vis tekstfelt")
        else:
            self.input_panel.pack(
                fill=tk.X, padx=14, pady=(0, 8), before=self.notebook
            )
            self.btn_toggle_input.configure(text="Skjul tekstfelt")

    def open_examples_tab(self) -> None:
        self.notebook.select(self.tab_examples)

    def cycle_theme(self) -> None:
        self.theme_idx = (self.theme_idx + 1) % len(THEME_ORDER)
        self.theme = THEMES[THEME_ORDER[self.theme_idx]]
        self._apply_theme()

    def toggle_font_size(self) -> None:
        self.large_font = not self.large_font
        self.font_scale = 1.16 if self.large_font else 1.0
        self._apply_theme()

    def _update_char_counter(self, _event: Optional[tk.Event] = None) -> None:
        text = self.txt_input.get("1.0", "end-1c")
        self.lbl_char_count.configure(
            text=f"{len(text)} tegn · {len(set(text))} unike"
        )

    def _schedule_live_update(self, _val: str) -> None:
        if not self._initialized:
            return
        if self._debounce_job is not None:
            try:
                self.after_cancel(self._debounce_job)
            except tk.TclError:
                pass
        self._debounce_job = self.after(180, self._run_live_if_valid)

    def _run_live_if_valid(self) -> None:
        self._debounce_job = None
        if not self.winfo_exists():
            return
        if self.txt_input.get("1.0", "end-1c"):
            self.run_analysis(silent_empty=True)

    def _set_merges_value(self, value: int) -> int:
        clamped = max(0, min(MAX_MERGES_LIMIT, int(value)))
        self.merges_var.set(clamped)
        self.merges_spin_var.set(str(clamped))
        return clamped

    def _on_scale_merges_move(self, val: str) -> None:
        try:
            self.merges_spin_var.set(str(int(float(val))))
        except ValueError:
            pass
        self._schedule_live_update(val)

    def _on_spin_merges_step(self) -> None:
        self._sync_spin_to_scale()
        self._schedule_live_update("spin")

    def _on_spin_merges_commit(self, _event: Optional[tk.Event] = None) -> None:
        self._sync_spin_to_scale()
        if self._initialized:
            self.run_analysis(silent_empty=True)

    def _sync_spin_to_scale(self) -> int:
        raw_txt = self.merges_spin_var.get().strip()
        try:
            parsed = int(raw_txt)
        except ValueError:
            parsed = int(self.merges_var.get())
        return self._set_merges_value(parsed)

    def _safe_get_merges(self) -> int:
        return self._sync_spin_to_scale()

    def _on_sample_selected(self, key: str) -> None:
        if key in SAMPLE_TEXTS:
            self.sample_var.set(key)
            self.txt_input.delete("1.0", tk.END)
            self.txt_input.insert("1.0", SAMPLE_TEXTS[key])
            self._update_char_counter()
            self.run_analysis()

    def _on_gain_metric_change(self) -> None:
        self._update_live_gain_badge()
        self._refresh_overview_tab()
        self._render_examples_table()

    def load_text_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Velg tekstfil for komprimeringsanalyse",
            filetypes=[
                ("Tekstfiler", "*.txt *.md *.py *.csv *.json"),
                ("Alle filer", "*.*"),
            ],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                content = fh.read()
            if not content:
                messagebox.showwarning("Tom fil", "Den valgte filen er tom.")
                return
            if len(content) > 12000:
                content = content[:12000]
                messagebox.showinfo(
                    "Fil forkortet for visualisering",
                    "Filen ble forkortet til de første tolv tusen tegnene for rask og oversiktlig tretegning.",
                )
            self.txt_input.delete("1.0", tk.END)
            self.txt_input.insert("1.0", safe_tk_text(content))
            self._update_char_counter()
            self.run_analysis()
        except OSError as exc:
            messagebox.showerror("Lesefeil", f"Kunne ikke lese filen: {exc}")

    def export_report(self) -> None:
        if self.bundle is None:
            return
        path = filedialog.asksaveasfilename(
            title="Lagre sammenligningsrapport",
            defaultextension=".txt",
            initialfile="supernode_rapport.txt",
            filetypes=[("Tekstfil", "*.txt"), ("Alle filer", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(build_text_report(self.bundle))
            messagebox.showinfo(
                "Rapport lagret", f"Rapporten ble lagret til:\n{path}"
            )
        except OSError as exc:
            messagebox.showerror("Lagringsfeil", f"Kunne ikke lagre rapporten: {exc}")

    def auto_optimize_merges(self) -> None:
        text = self.txt_input.get("1.0", "end-1c")
        if not text:
            messagebox.showwarning("Tom tekst", "Skriv inn tekst før optimalisering.")
            return
        include_cb = self.gain_metric_var.get() == "total"
        best_m, _ = find_optimal_merges(
            text, max_candidate=MAX_MERGES_LIMIT, include_codebook=include_cb
        )
        self._set_merges_value(best_m)
        self.run_analysis()

    def run_analysis(self, silent_empty: bool = False) -> None:
        self._stop_playback()
        text = self.txt_input.get("1.0", "end-1c")
        self._update_char_counter()
        if not text:
            if not silent_empty:
                messagebox.showwarning(
                    "Tom tekst", "Skriv inn minst ett tegn før analyse."
                )
            return

        merges = self._safe_get_merges()
        lut_k = max(MIN_LUT_K, min(MAX_LUT_K, int(self.lut_k_var.get())))

        self.bundle = analyze_text(text=text, max_merges=merges, lut_k=lut_k)
        used_m = len(self.bundle.merge_history)
        if used_m < merges:
            self.lbl_merges_used.configure(text=f"brukt {used_m} (maks)")
        else:
            self.lbl_merges_used.configure(text=f"brukt {used_m}")

        std = self.bundle.standard
        blk = self.bundle.block
        all_ok = (
            std.tree_decoded_ok
            and std.lut_decoded_ok
            and std.is_prefix_free
            and blk.tree_decoded_ok
            and blk.lut_decoded_ok
            and blk.is_prefix_free
        )
        if all_ok:
            self.lbl_status_badge.configure(
                text="Tapsfri & prefiksfri: OK",
                bg=self.theme["ok_bg"],
                fg=self.theme["ok_fg"],
            )
        else:
            self.lbl_status_badge.configure(
                text="Avvik i verifisering",
                bg=self.theme["loss_bg"],
                fg=self.theme["loss_fg"],
            )

        self._update_live_gain_badge()
        self._refresh_overview_tab()
        self._refresh_examples_tab(merges)
        self._refresh_trees_tab()
        self._reset_steps()
        self._refresh_lut_tab()

    def _update_live_gain_badge(self) -> None:
        if self.bundle is None:
            return
        std = self.bundle.standard
        blk = self.bundle.block
        metric = self.gain_metric_var.get()
        if metric == "payload":
            status, diff, pct = classify_gain(std.payload_bits, blk.payload_bits)
            tag_lbl = "Bitstrøm"
        else:
            status, diff, pct = classify_gain(std.total_bits, blk.total_bits)
            tag_lbl = "Totalt"

        t = self.theme
        if status == "gain":
            txt = f"Gevinst ({tag_lbl}): {pct:+.1f} % ({diff:+d} bit)"
            bg, fg, bdr = t["gain_bg"], t["gain_fg"], t["gain_border"]
        elif status == "loss":
            txt = f"Tap ({tag_lbl}): {pct:+.1f} % ({diff:+d} bit)"
            bg, fg, bdr = t["loss_bg"], t["loss_fg"], t["loss_border"]
        else:
            txt = f"Nøytral ({tag_lbl}): {pct:+.1f} % ({diff:+d} bit)"
            bg, fg, bdr = t["neutral_bg"], t["neutral_fg"], t["neutral_border"]

        self.lbl_live_gain.configure(
            text=txt,
            bg=bg,
            fg=fg,
            highlightbackground=bdr,
            font=self._font("Segoe UI", 8, "bold"),
        )

    def _refresh_overview_tab(self) -> None:
        b = self.bundle
        if b is None:
            return
        std = b.standard
        blk = b.block
        raw = max(1, b.raw_utf8_bits)

        pay_status, diff_payload, diff_payload_pct = classify_gain(
            std.payload_bits, blk.payload_bits
        )
        tot_status, diff_total, diff_total_pct = classify_gain(
            std.total_bits, blk.total_bits
        )
        speedup_std = std.payload_bits / max(1, std.lut_lookups)
        speedup_blk = blk.payload_bits / max(1, blk.lut_lookups)

        # Oppdater nøkkeltall-kort med tydelig fargekode (grønn / rød / ingen farge)
        self.kpi_payload.set_content(
            f"{diff_payload_pct:+.1f} % ({diff_payload:+d} bit)",
            f"{blk.payload_bits} bit mot {std.payload_bits} bit (vanlig)",
            status=pay_status,
        )
        self.kpi_total.set_content(
            f"{diff_total_pct:+.1f} % ({diff_total:+d} bit)",
            (
                f"{blk.total_bits} bit mot {std.total_bits} bit (vanlig)"
                if tot_status != "loss"
                else f"{blk.total_bits} bit ({-diff_total} bit ekstra ordbok)"
            ),
            status=tot_status,
        )
        self.kpi_bpc.set_content(
            f"{blk.avg_bits_per_char:.2f} bit/tegn",
            f"Vanlig: {std.avg_bits_per_char:.2f} · Entropi: {b.entropy_char_bits:.2f}",
            status=pay_status if pay_status != "neutral" else None,
        )
        self.kpi_speed.set_content(
            f"{speedup_blk:.2f}x færre oppslag",
            f"{blk.lut_lookups} oppslag vs {blk.payload_bits} steg (k={b.lut_k})",
            status="gain" if speedup_blk > 1.05 else None,
        )

        for row in self.cmp_tree.get_children():
            self.cmp_tree.delete(row)

        def pct_saved(bits: float) -> str:
            return f"{(1.0 - bits / raw) * 100.0:+.1f} %"

        active_blk_tag = (
            tot_status if self.gain_metric_var.get() == "total" else pay_status
        )

        rows = [
            (
                (
                    "Rå tekst (UTF-8)",
                    f"{b.raw_utf8_bits} bit",
                    f"{b.raw_utf8_bits / b.raw_char_count:.2f}",
                    "Referanse",
                    f"{b.raw_utf8_bits} bit",
                    f"{b.raw_char_count} tegn",
                    f"{b.raw_char_count} tegn, {len(std.codes)} unike",
                ),
                "neutral",
            ),
            (
                (
                    "Shannon-entropi (tegn-grense)",
                    f"{b.entropy_total_bits:.0f} bit",
                    f"{b.entropy_char_bits:.2f}",
                    pct_saved(b.entropy_total_bits),
                    "—",
                    "Teoretisk",
                    "Nedre grense for enkelttegn",
                ),
                "neutral",
            ),
            (
                (
                    "Vanlig Huffman (bit-for-bit)",
                    f"{std.payload_bits} bit",
                    f"{std.avg_bits_per_char:.2f}",
                    pct_saved(std.payload_bits),
                    f"{std.total_bits} bit",
                    f"{std.payload_bits} steg",
                    f"Høyde {std.tree_height}, {std.leaf_count} løv, {std.internal_supernode_count} interne",
                ),
                "neutral",
            ),
            (
                (
                    f"Vanlig Huffman + {b.lut_k}-bit LUT",
                    f"{std.payload_bits} bit",
                    f"{std.avg_bits_per_char:.2f}",
                    pct_saved(std.payload_bits),
                    f"{std.total_bits} bit",
                    f"{std.lut_lookups} oppslag",
                    f"{len(std.lut_tables)} tabeller ({len(std.lut_tables) * (1 << b.lut_k)} rader)",
                ),
                "neutral",
            ),
            (
                (
                    "Blokk-supernoder (bit-for-bit)",
                    f"{blk.payload_bits} bit",
                    f"{blk.avg_bits_per_char:.2f}",
                    pct_saved(blk.payload_bits),
                    f"{blk.total_bits} bit",
                    f"{blk.payload_bits} steg",
                    f"{len(b.merge_history)} sammenslåinger, {blk.leaf_count} løv",
                ),
                active_blk_tag,
            ),
            (
                (
                    f"Blokk-supernoder + {b.lut_k}-bit LUT",
                    f"{blk.payload_bits} bit",
                    f"{blk.avg_bits_per_char:.2f}",
                    pct_saved(blk.payload_bits),
                    f"{blk.total_bits} bit",
                    f"{blk.lut_lookups} oppslag",
                    f"{len(blk.lut_tables)} tabeller ({len(blk.lut_tables) * (1 << b.lut_k)} rader)",
                ),
                active_blk_tag,
            ),
        ]
        for vals, tag in rows:
            self.cmp_tree.insert("", tk.END, values=vals, tags=(tag,))

        self.chart_bits.set_data(
            "Komprimeringsstørrelse i bits (lavere er bedre)",
            [
                ("Rå UTF-8", float(b.raw_utf8_bits), "bar_raw", f"{b.raw_utf8_bits} bit"),
                (
                    "Shannon-entropi",
                    float(b.entropy_total_bits),
                    "bar_entropy",
                    f"{b.entropy_total_bits:.0f} bit",
                ),
                (
                    "Vanlig Huffman (payload)",
                    float(std.payload_bits),
                    "bar_huff",
                    f"{std.payload_bits} bit",
                ),
                (
                    "Vanlig Huffman (totalt)",
                    float(std.total_bits),
                    "bar_huff_tot",
                    f"{std.total_bits} bit",
                ),
                (
                    "Blokk-supernoder (payload)",
                    float(blk.payload_bits),
                    "bar_block",
                    f"{blk.payload_bits} bit",
                ),
                (
                    "Blokk-supernoder (totalt)",
                    float(blk.total_bits),
                    "bar_block_tot",
                    f"{blk.total_bits} bit",
                ),
            ],
        )

        self.chart_ops.set_data(
            "Dekodingsarbeid i steg/oppslag (lavere er raskere)",
            [
                (
                    "Vanlig Huffman (bit-for-bit)",
                    float(std.payload_bits),
                    "bar_huff",
                    f"{std.payload_bits} steg",
                ),
                (
                    f"Vanlig Huffman + {b.lut_k}-bit LUT",
                    float(std.lut_lookups),
                    "bar_lut",
                    f"{std.lut_lookups} ({speedup_std:.2f}x)",
                ),
                (
                    "Blokk-supernoder (bit-for-bit)",
                    float(blk.payload_bits),
                    "bar_block",
                    f"{blk.payload_bits} steg",
                ),
                (
                    f"Blokk-supernoder + {b.lut_k}-bit LUT",
                    float(blk.lut_lookups),
                    "bar_block_tot",
                    f"{blk.lut_lookups} ({speedup_blk:.2f}x)",
                ),
            ],
        )

        top_merges = ", ".join(
            f"{format_symbol(m[2])} (×{m[3]})" for m in b.merge_history[:6]
        ) or "Ingen sammenslåinger utført"

        lines = [
            f"1. Blokk-supernoder (symbolgruppering): Ren bitstrøm endret seg med {diff_payload:+d} bits "
            f"({diff_payload_pct:+.1f} %) mot vanlig Huffman — fra {std.avg_bits_per_char:.2f} til "
            f"{blk.avg_bits_per_char:.2f} bit/tegn (Shannon tegn-entropi: {b.entropy_char_bits:.2f} bit/tegn).",
            (
                f"   • Totalstørrelse inkl. ordbok (GRØNN): Sparer {diff_total} bits ({diff_total_pct:+.1f} %) totalt."
                if tot_status == "gain"
                else (
                    f"   • Totalstørrelse inkl. ordbok (RØD): Med {len(b.merge_history)} sammenslåinger øker ordboken med "
                    f"{blk.codebook_bits - std.codebook_bits} bits slik at totalen blir {-diff_total} bits større. "
                    f"Prøv «Auto-optimaliser» for optimal balanse."
                    if tot_status == "loss"
                    else "   • Totalstørrelse inkl. ordbok (NØYTRAL): Ingen vesentlig forskjell mot vanlig Huffman på denne teksten."
                )
            ),
            f"   • Hyppigste supersymboler: {top_merges}.",
            f"2. Bunn-opp Huffman-supernoder: Blokk-treet har {blk.internal_supernode_count} interne supernoder "
            f"(høyde {blk.tree_height}) mot {std.internal_supernode_count} (høyde {std.tree_height}) for vanlig Huffman.",
            f"3. Dekoder-supernode ({b.lut_k}-bit LUT): Reduserer dekodingsoppslagene med {speedup_std:.2f}x "
            f"(vanlig) og {speedup_blk:.2f}x (blokk) uten å endre en eneste bit i bitstrømmen.",
        ]
        self._set_readonly_text(self.txt_insight, "\n".join(lines))

    def _refresh_examples_tab(self, merges: int) -> None:
        self.sample_evals = [
            evaluate_sample_quick(name, txt, merges)
            for name, txt in SAMPLE_TEXTS.items()
        ]
        self._render_examples_table()

    def _render_examples_table(self) -> None:
        metric = self.gain_metric_var.get()
        for row in self.ex_tree.get_children():
            self.ex_tree.delete(row)

        n_gain = 0
        n_loss = 0
        n_neutral = 0

        for idx, ev in enumerate(self.sample_evals):
            status = ev.total_status if metric == "total" else ev.payload_status
            if status == "gain":
                n_gain += 1
                verdict = "● Gevinst"
            elif status == "loss":
                n_loss += 1
                verdict = "● Tap (overhead)"
            else:
                n_neutral += 1
                verdict = "○ Nøytral"

            self.ex_tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(
                    ev.name,
                    ev.char_count,
                    f"{ev.std_total} bit",
                    f"{ev.blk_total} bit",
                    f"{ev.payload_pct:+.1f} % ({ev.payload_diff:+d})",
                    f"{ev.total_pct:+.1f} % ({ev.total_diff:+d})",
                    verdict,
                ),
                tags=(status,),
            )

        self.lbl_ex_cnt_gain.configure(text=f"Grønn — Gevinst: {n_gain}")
        self.lbl_ex_cnt_loss.configure(text=f"Rød — Tap: {n_loss}")
        self.lbl_ex_cnt_neutral.configure(
            text=f"Ingen farge — Nøytral: {n_neutral}"
        )

        # Oppdater nedtrekkslisten med samme grønn/rød/nøytral fargekoding
        dropdown_items = []
        for ev in self.sample_evals:
            st = ev.total_status if metric == "total" else ev.payload_status
            pct = ev.total_pct if metric == "total" else ev.payload_pct
            dropdown_items.append((ev.name, st, f"{pct:+.1f}%"))
        self.sample_dropdown.set_items(dropdown_items, selected_name=self.sample_var.get())

        # Vis aktivt eksempel i forhåndsvisningen hvis mulig
        curr_name = self.sample_var.get()
        if curr_name in SAMPLE_TEXTS:
            self._set_readonly_text(self.txt_ex_preview, SAMPLE_TEXTS[curr_name])

    def _on_example_row_select(self, _event: tk.Event) -> None:
        sel = self.ex_tree.selection()
        if sel and sel[0].isdigit():
            idx = int(sel[0])
            if 0 <= idx < len(self.sample_evals):
                name = self.sample_evals[idx].name
                self._set_readonly_text(self.txt_ex_preview, SAMPLE_TEXTS[name])

    def _on_example_row_activate(self, _event: tk.Event) -> None:
        self.load_selected_example_from_table()

    def load_selected_example_from_table(self) -> None:
        sel = self.ex_tree.selection()
        if not sel or not sel[0].isdigit():
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.sample_evals):
            name = self.sample_evals[idx].name
            self.sample_var.set(name)
            self.sample_dropdown.set_selected(name)
            self.txt_input.delete("1.0", tk.END)
            self.txt_input.insert("1.0", SAMPLE_TEXTS[name])
            self._update_char_counter()
            self.run_analysis()
            self.notebook.select(self.tab_overview)
            self.ov_scroll.scroll_to_top()

    def _update_tree_layout(self) -> None:
        self.canvas_std.pack_forget()
        self.canvas_blk.pack_forget()
        mode = self.tree_view_mode.get()
        if mode == "both":
            self.canvas_std.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
            self.canvas_blk.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 0))
        elif mode == "standard":
            self.canvas_std.pack(fill=tk.BOTH, expand=True)
        else:
            self.canvas_blk.pack(fill=tk.BOTH, expand=True)

        if self._fit_trees_job is not None:
            try:
                self.after_cancel(self._fit_trees_job)
            except tk.TclError:
                pass
        self._fit_trees_job = self.after(40, self._fit_tree_canvases)

    def _fit_tree_canvases(self) -> None:
        self._fit_trees_job = None
        if not self.winfo_exists():
            return
        self.canvas_std.fit_to_view()
        self.canvas_blk.fit_to_view()

    def _refresh_trees_tab(self) -> None:
        b = self.bundle
        if b is None:
            return
        self.canvas_std.set_title(
            f"Vanlig Huffman · {b.standard.leaf_count} løv · {b.standard.payload_bits} bit ({b.standard.avg_bits_per_char:.2f} bit/tegn)"
        )
        self.canvas_blk.set_title(
            f"Blokk-supernoder · {b.block.leaf_count} løv · {b.block.payload_bits} bit ({b.block.avg_bits_per_char:.2f} bit/tegn)"
        )
        self.canvas_std.set_forest([b.standard.root], auto_fit=True)
        self.canvas_blk.set_forest([b.block.root], auto_fit=True)

        self.txt_tokens.configure(state=tk.NORMAL)
        self.txt_tokens.delete("1.0", tk.END)
        for tok in b.block.tokens[:600]:
            shown = safe_tk_text(tok).replace("\n", "↵\n")
            tag = "super" if len(tok) > 1 else "single"
            self.txt_tokens.insert(tk.END, shown, tag)
            self.txt_tokens.insert(tk.END, " ")
        if len(b.block.tokens) > 600:
            self.txt_tokens.insert(
                tk.END, f"… ({len(b.block.tokens) - 600} flere tokens)"
            )
        self.txt_tokens.configure(state=tk.DISABLED)

        for row in self.code_tree.get_children():
            self.code_tree.delete(row)
        self._code_row_to_symbol.clear()
        counts = Counter(b.block.tokens)
        for idx, (sym, freq) in enumerate(counts.most_common(80)):
            code = b.block.codes[sym]
            kind = "Supersymbol" if len(sym) > 1 else "Enkelttegn"
            bpc = len(code) / max(1, len(sym))
            iid = f"c{idx}"
            self._code_row_to_symbol[iid] = sym
            self.code_tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(format_symbol(sym), kind, freq, code, f"{bpc:.2f}"),
            )

    def _on_code_row_selected(self, _event: tk.Event) -> None:
        sel = self.code_tree.selection()
        if sel and sel[0] in self._code_row_to_symbol:
            sym = self._code_row_to_symbol[sel[0]]
            self.canvas_blk.highlight_symbol(sym)

    def _active_steps_result(self) -> Optional[CodingResult]:
        if self.bundle is None:
            return None
        return (
            self.bundle.block
            if self.step_mode.get() == "block"
            else self.bundle.standard
        )

    def _reset_steps(self) -> None:
        self._stop_playback()
        self.step_idx = 0
        res = self._active_steps_result()
        max_idx = max(0, len(res.steps) - 1) if res else 0
        self.scale_step.configure(to=max_idx)
        self._render_current_step()

    def _on_step_slider_move(self, val: str) -> None:
        if self._updating_step_slider:
            return
        self._stop_playback()
        try:
            idx = int(float(val))
        except ValueError:
            return
        if idx != self.step_idx:
            self.step_idx = idx
            self._render_current_step()

    def _render_current_step(self) -> None:
        res = self._active_steps_result()
        if res is None or not res.steps:
            return
        self.step_idx = max(0, min(self.step_idx, len(res.steps) - 1))
        self._updating_step_slider = True
        self.step_slider_var.set(self.step_idx)
        self._updating_step_slider = False

        st = res.steps[self.step_idx]
        self.lbl_step_pos.configure(text=f"Steg {self.step_idx + 1} / {len(res.steps)}")
        self.step_banner.configure(text=st.description)
        self.canvas_steps.set_forest(
            st.forest,
            highlighted_ids=st.highlighted_ids,
            new_supernode_id=st.new_supernode_id,
            auto_fit=True,
        )

    def step_first(self) -> None:
        self._stop_playback()
        self.step_idx = 0
        self._render_current_step()

    def step_prev(self) -> None:
        self._stop_playback()
        self.step_idx = max(0, self.step_idx - 1)
        self._render_current_step()

    def step_next(self) -> None:
        res = self._active_steps_result()
        if res is None:
            return
        if self.step_idx < len(res.steps) - 1:
            self.step_idx += 1
            self._render_current_step()

    def step_last(self) -> None:
        self._stop_playback()
        res = self._active_steps_result()
        if res is None:
            return
        self.step_idx = len(res.steps) - 1
        self._render_current_step()

    def step_toggle_play(self) -> None:
        if self.playing:
            self._stop_playback()
            return
        res = self._active_steps_result()
        if res is None:
            return
        if self.step_idx >= len(res.steps) - 1:
            self.step_idx = 0
            self._render_current_step()
        self.playing = True
        self.btn_step_play.configure(text="⏸ Pause")
        self._schedule_next_step()

    def _schedule_next_step(self) -> None:
        if not self.playing or not self.winfo_exists():
            return
        res = self._active_steps_result()
        if res is None or self.step_idx >= len(res.steps) - 1:
            self._stop_playback()
            return
        delay_map = {"Langsom": 1350, "Normal": 750, "Rask": 320}
        delay = delay_map.get(self.step_speed_var.get(), 750)
        self.play_job = self.after(delay, self._advance_playback)

    def _advance_playback(self) -> None:
        if not self.playing or not self.winfo_exists():
            return
        self.step_idx += 1
        self._render_current_step()
        self._schedule_next_step()

    def _stop_playback(self) -> None:
        self.playing = False
        if self.play_job is not None:
            try:
                self.after_cancel(self.play_job)
            except tk.TclError:
                pass
            self.play_job = None
        if hasattr(self, "btn_step_play") and self.winfo_exists():
            self.btn_step_play.configure(text="▶ Spill av")

    def _active_lut_result(self) -> Optional[CodingResult]:
        if self.bundle is None:
            return None
        return (
            self.bundle.block
            if self.lut_source_mode.get() == "block"
            else self.bundle.standard
        )

    def _refresh_lut_tab(self) -> None:
        res = self._active_lut_result()
        if res is None or self.bundle is None:
            return
        labels = []
        for tid in sorted(res.lut_tables.keys()):
            tbl = res.lut_tables[tid]
            pfx = tbl.prefix_path if tbl.prefix_path else "ROT"
            labels.append(f"T{tid} (prefiks: {pfx})")
        self.lut_table_combo.configure(values=labels)
        self.lut_selected_tid = res.lut_root_id
        if labels:
            self.lut_table_var.set(labels[0])

        speedup = res.payload_bits / max(1, res.lut_lookups)
        total_rows = len(res.lut_tables) * (1 << self.bundle.lut_k)
        self.lbl_lut_summary.configure(
            text=(
                f"{len(res.lut_tables)} tabeller · {total_rows} rader · "
                f"{res.lut_lookups} oppslag ({speedup:.2f}x færre)"
            )
        )

        self._populate_lut_table(self.lut_selected_tid)

        for item in self.trace_tree.get_children():
            self.trace_tree.delete(item)
        for ev in res.lut_trace:
            self.trace_tree.insert(
                "",
                tk.END,
                iid=str(ev.step_num - 1),
                values=(ev.step_num, f"T{ev.table_id}", ev.window_bits, ev.action),
            )

        self.lut_sim_idx = 0
        self._render_lut_sim_state()

    def _on_lut_table_selected(self, _event: tk.Event) -> None:
        val = self.lut_table_var.get()
        if val.startswith("T"):
            tid_str = val.split(" ", 1)[0][1:]
            if tid_str.isdigit():
                self.lut_selected_tid = int(tid_str)
                self._populate_lut_table(self.lut_selected_tid)

    def _populate_lut_table(
        self, tid: int, highlight_idx: Optional[int] = None
    ) -> None:
        res = self._active_lut_result()
        if res is None or tid not in res.lut_tables:
            return
        tbl = res.lut_tables[tid]
        for row in self.lut_tree.get_children():
            self.lut_tree.delete(row)

        for idx, entry in enumerate(tbl.entries):
            if entry.entry_type == "SYMBOL":
                type_lbl = "SYMBOL"
                res_lbl = f"Symbol {format_symbol(entry.symbol or '')}"
            else:
                type_lbl = "UNDER-SUPERNODE"
                res_lbl = f"Hopp → T{entry.target_table_id}"
            rest_lbl = entry.leftover_bits if entry.leftover_bits else "—"
            self.lut_tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(
                    entry.bit_pattern,
                    type_lbl,
                    res_lbl,
                    f"{entry.bits_used} bit",
                    rest_lbl,
                ),
            )
        if highlight_idx is not None and self.lut_tree.exists(str(highlight_idx)):
            self.lut_tree.selection_set(str(highlight_idx))
            self.lut_tree.see(str(highlight_idx))

    def _render_lut_sim_state(self) -> None:
        res = self._active_lut_result()
        if res is None or self.bundle is None or not res.lut_trace:
            return
        self.lut_sim_idx = max(0, min(self.lut_sim_idx, len(res.lut_trace) - 1))
        ev = res.lut_trace[self.lut_sim_idx]

        if ev.table_id != self.lut_selected_tid:
            self.lut_selected_tid = ev.table_id
            tbl = res.lut_tables[ev.table_id]
            pfx = tbl.prefix_path if tbl.prefix_path else "ROT"
            self.lut_table_var.set(f"T{ev.table_id} (prefiks: {pfx})")
        self._populate_lut_table(ev.table_id, highlight_idx=ev.entry_index)

        target_iid = str(self.lut_sim_idx)
        if self.trace_tree.exists(target_iid):
            if self.trace_tree.selection() != (target_iid,):
                self._updating_trace_sel = True
                try:
                    self.trace_tree.selection_set(target_iid)
                finally:
                    self._updating_trace_sel = False
            self.trace_tree.see(target_iid)

        self.lbl_lut_action.configure(
            text=(
                f"Oppslag #{ev.step_num} i tabell T{ev.table_id} ved bitposisjon {ev.bit_pos}: "
                f"leste vindu '{ev.window_bits}' → {ev.action}"
            )
        )

        k = self.bundle.lut_k
        bs_preview = res.bitstream[:900]
        start = min(ev.bit_pos, len(bs_preview))
        end = min(start + k, len(bs_preview))

        self.txt_bitstream.configure(state=tk.NORMAL)
        self.txt_bitstream.delete("1.0", tk.END)
        self.txt_bitstream.insert(tk.END, bs_preview[:start], "done")
        self.txt_bitstream.insert(tk.END, bs_preview[start:end], "window")
        self.txt_bitstream.insert(tk.END, bs_preview[end:], "rest")
        if len(res.bitstream) > 900:
            self.txt_bitstream.insert(
                tk.END, f" … ({len(res.bitstream) - 900} flere bits)", "done"
            )
        self.txt_bitstream.configure(state=tk.DISABLED)

        decoded_so_far = safe_tk_text(self.bundle.raw_text[: ev.decoded_prefix_len])
        self._set_readonly_text(self.txt_decoded_live, decoded_so_far)

    def _on_trace_row_click(self, _event: tk.Event) -> None:
        if self._updating_trace_sel:
            return
        sel = self.trace_tree.selection()
        if sel and sel[0].isdigit():
            new_idx = int(sel[0])
            if new_idx != self.lut_sim_idx:
                self.lut_sim_idx = new_idx
                self._render_lut_sim_state()

    def lut_sim_reset(self) -> None:
        self.lut_sim_idx = 0
        self._render_lut_sim_state()

    def lut_sim_prev(self) -> None:
        self.lut_sim_idx = max(0, self.lut_sim_idx - 1)
        self._render_lut_sim_state()

    def lut_sim_next(self) -> None:
        res = self._active_lut_result()
        if res is None:
            return
        self.lut_sim_idx = min(len(res.lut_trace) - 1, self.lut_sim_idx + 1)
        self._render_lut_sim_state()

    @staticmethod
    def _set_readonly_text(widget: scrolledtext.ScrolledText, text: str) -> None:
        widget.configure(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert("1.0", safe_tk_text(text))
        widget.configure(state=tk.DISABLED)


def run_app() -> None:
    app = SupernodeVisualizerApp()
    app.mainloop()


if __name__ == "__main__":
    run_app()
