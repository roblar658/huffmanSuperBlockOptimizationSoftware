"""Rene fargetemaer med høy kontrast, gevinst-markering og rike eksempeltekster."""

from typing import Dict


THEMES: Dict[str, Dict[str, str]] = {
    "light": {
        "name": "Lys ren",
        "bg": "#F4F6F9",
        "panel": "#FFFFFF",
        "panel_alt": "#EEF2F7",
        "input_bg": "#FFFFFF",
        "text": "#111827",
        "text_muted": "#475569",
        "border": "#D5DDE8",
        "border_strong": "#94A3B8",
        "accent": "#1D4ED8",
        "accent_hover": "#1E40AF",
        "accent_fg": "#FFFFFF",
        "button_bg": "#E8EEF5",
        "button_active": "#D4DFEC",
        "canvas_bg": "#FAFBFD",
        "edge": "#64748B",
        "edge_pill_bg": "#FFFFFF",
        "edge_pill_fg": "#0F172A",
        "leaf_fill": "#ECFAF4",
        "leaf_outline": "#0F766E",
        "leaf_fg": "#064E3B",
        "super_leaf_fill": "#FFF8E6",
        "super_leaf_outline": "#B45309",
        "super_leaf_fg": "#78350F",
        "internal_fill": "#EEF4FF",
        "internal_outline": "#1D4ED8",
        "internal_fg": "#1E3A8A",
        "highlight_fill": "#FFF1F2",
        "highlight_outline": "#BE123C",
        "highlight_fg": "#881337",
        "hover_outline": "#0F172A",
        "bar_raw": "#64748B",
        "bar_entropy": "#6D28D9",
        "bar_huff": "#2563EB",
        "bar_huff_tot": "#1E40AF",
        "bar_block": "#D97706",
        "bar_block_tot": "#0F766E",
        "bar_lut": "#0F766E",
        "tag_super_bg": "#FEF3C7",
        "tag_super_fg": "#78350F",
        "tag_char_bg": "#F1F5F9",
        "tag_char_fg": "#1E293B",
        "bit_done_fg": "#94A3B8",
        "bit_win_bg": "#1D4ED8",
        "bit_win_fg": "#FFFFFF",
        "bit_rest_fg": "#111827",
        "ok_bg": "#E6F7EE",
        "ok_fg": "#065F46",
        "gain_bg": "#DCFCE7",
        "gain_fg": "#064E3B",
        "gain_border": "#15803D",
        "loss_bg": "#FFE4E6",
        "loss_fg": "#881337",
        "loss_border": "#BE123C",
        "neutral_bg": "#FFFFFF",
        "neutral_fg": "#111827",
        "neutral_border": "#D5DDE8",
        "row_select": "#1D4ED8",
        "row_select_fg": "#FFFFFF",
        "kpi_accent_a": "#1D4ED8",
        "kpi_accent_b": "#0F766E",
        "kpi_accent_c": "#B45309",
    },
    "dark": {
        "name": "Mørk ren",
        "bg": "#0F172A",
        "panel": "#162033",
        "panel_alt": "#1E293B",
        "input_bg": "#111A2C",
        "text": "#F8FAFC",
        "text_muted": "#CBD5E1",
        "border": "#2E3C54",
        "border_strong": "#475569",
        "accent": "#38BDF8",
        "accent_hover": "#7DD3FC",
        "accent_fg": "#082F49",
        "button_bg": "#243247",
        "button_active": "#334155",
        "canvas_bg": "#10192B",
        "edge": "#94A3B8",
        "edge_pill_bg": "#1E293B",
        "edge_pill_fg": "#F8FAFC",
        "leaf_fill": "#113332",
        "leaf_outline": "#2DD4BF",
        "leaf_fg": "#F0FDFA",
        "super_leaf_fill": "#3B2A14",
        "super_leaf_outline": "#FBBF24",
        "super_leaf_fg": "#FFFBEB",
        "internal_fill": "#1A2C4E",
        "internal_outline": "#60A5FA",
        "internal_fg": "#EFF6FF",
        "highlight_fill": "#4C1728",
        "highlight_outline": "#FB7185",
        "highlight_fg": "#FFF1F2",
        "hover_outline": "#F8FAFC",
        "bar_raw": "#94A3B8",
        "bar_entropy": "#A78BFA",
        "bar_huff": "#38BDF8",
        "bar_huff_tot": "#0284C7",
        "bar_block": "#FBBF24",
        "bar_block_tot": "#2DD4BF",
        "bar_lut": "#2DD4BF",
        "tag_super_bg": "#473316",
        "tag_super_fg": "#FEF3C7",
        "tag_char_bg": "#1E293B",
        "tag_char_fg": "#E2E8F0",
        "bit_done_fg": "#64748B",
        "bit_win_bg": "#38BDF8",
        "bit_win_fg": "#082F49",
        "bit_rest_fg": "#F8FAFC",
        "ok_bg": "#0F382B",
        "ok_fg": "#86EFAC",
        "gain_bg": "#113D2E",
        "gain_fg": "#BBF7D0",
        "gain_border": "#22C55E",
        "loss_bg": "#4A1826",
        "loss_fg": "#FECDD3",
        "loss_border": "#F43F5E",
        "neutral_bg": "#162033",
        "neutral_fg": "#F8FAFC",
        "neutral_border": "#2E3C54",
        "row_select": "#0284C7",
        "row_select_fg": "#FFFFFF",
        "kpi_accent_a": "#38BDF8",
        "kpi_accent_b": "#2DD4BF",
        "kpi_accent_c": "#FBBF24",
    },
    "colorblind": {
        "name": "Fargeblind-vennlig",
        "bg": "#F7F8FA",
        "panel": "#FFFFFF",
        "panel_alt": "#EDF0F5",
        "input_bg": "#FFFFFF",
        "text": "#0B0F17",
        "text_muted": "#3B4554",
        "border": "#CFD7E3",
        "border_strong": "#64748B",
        "accent": "#0072B2",
        "accent_hover": "#005A8D",
        "accent_fg": "#FFFFFF",
        "button_bg": "#E6ECF3",
        "button_active": "#D1DCE8",
        "canvas_bg": "#FCFDFF",
        "edge": "#4B5563",
        "edge_pill_bg": "#FFFFFF",
        "edge_pill_fg": "#0B0F17",
        "leaf_fill": "#E8F4FA",
        "leaf_outline": "#0072B2",
        "leaf_fg": "#003B5C",
        "super_leaf_fill": "#FFF5E0",
        "super_leaf_outline": "#C47D00",
        "super_leaf_fg": "#5E3B00",
        "internal_fill": "#F8ECF3",
        "internal_outline": "#9E4678",
        "internal_fg": "#541E3D",
        "highlight_fill": "#FFF2CC",
        "highlight_outline": "#B84A00",
        "highlight_fg": "#592200",
        "hover_outline": "#0B0F17",
        "bar_raw": "#5C687A",
        "bar_entropy": "#9E4678",
        "bar_huff": "#0072B2",
        "bar_huff_tot": "#004E7A",
        "bar_block": "#D55E00",
        "bar_block_tot": "#009E73",
        "bar_lut": "#009E73",
        "tag_super_bg": "#FFE7BA",
        "tag_super_fg": "#5E3B00",
        "tag_char_bg": "#EDF0F5",
        "tag_char_fg": "#0B0F17",
        "bit_done_fg": "#8A95A5",
        "bit_win_bg": "#0072B2",
        "bit_win_fg": "#FFFFFF",
        "bit_rest_fg": "#0B0F17",
        "ok_bg": "#E2F5EE",
        "ok_fg": "#005A40",
        "gain_bg": "#E2F5EE",
        "gain_fg": "#005A40",
        "gain_border": "#009E73",
        "loss_bg": "#FDECEB",
        "loss_fg": "#9A1B1B",
        "loss_border": "#D55E00",
        "neutral_bg": "#FFFFFF",
        "neutral_fg": "#0B0F17",
        "neutral_border": "#CFD7E3",
        "row_select": "#0072B2",
        "row_select_fg": "#FFFFFF",
        "kpi_accent_a": "#0072B2",
        "kpi_accent_b": "#009E73",
        "kpi_accent_c": "#D55E00",
    },
}

THEME_ORDER = ["light", "dark", "colorblind"]


SAMPLE_TEXTS: Dict[str, str] = {
    "Serverlogg (gjentatte felt)": (
        "[INFO] 2026-12-25 09:00:01 status=OK service=auth latency=12ms\n"
        "[INFO] 2026-12-25 09:00:02 status=OK service=auth latency=11ms\n"
        "[WARN] 2026-12-25 09:00:03 status=RETRY service=auth latency=45ms\n"
        "[INFO] 2026-12-25 09:00:04 status=OK service=cache latency=10ms\n"
        "[INFO] 2026-12-25 09:00:05 status=OK service=cache latency=11ms\n"
        "[INFO] 2026-12-25 09:00:06 status=OK service=auth latency=12ms\n"
        "[INFO] 2026-12-25 09:00:07 status=OK service=cache latency=10ms\n"
        "[INFO] 2026-12-25 09:00:08 status=OK service=auth latency=11ms\n"
    ),
    "DNA-sekvens med motiver": (
        "ACGTTACGACGTTACGATGCTACGACGTTACGACGTTACGATGCTACG" * 10
    ),
    "JSON-data (strukturerte nøkler)": (
        '[{"id":101,"status":"ok","type":"node","active":true},'
        '{"id":102,"status":"ok","type":"node","active":true},'
        '{"id":103,"status":"ok","type":"node","active":false},'
        '{"id":104,"status":"ok","type":"node","active":true},'
        '{"id":105,"status":"ok","type":"node","active":true},'
        '{"id":106,"status":"ok","type":"node","active":true},'
        '{"id":107,"status":"ok","type":"node","active":false}]'
    ),
    "HTML-tabell (gjentatte tagger)": (
        "<table>\n"
        "  <tr><td>node-01</td><td>aktiv</td><td>ok</td></tr>\n"
        "  <tr><td>node-02</td><td>aktiv</td><td>ok</td></tr>\n"
        "  <tr><td>node-03</td><td>aktiv</td><td>ok</td></tr>\n"
        "  <tr><td>node-04</td><td>pause</td><td>ok</td></tr>\n"
        "  <tr><td>node-05</td><td>aktiv</td><td>ok</td></tr>\n"
        "  <tr><td>node-06</td><td>aktiv</td><td>ok</td></tr>\n"
        "  <tr><td>node-07</td><td>aktiv</td><td>ok</td></tr>\n"
        "</table>\n"
    ),
    "CSV-måledata (sensorlogg)": (
        "tid,sensor,rom,verdi,enhet\n"
        "08:00,TEMP,stue,21.4,C\n"
        "08:05,TEMP,stue,21.5,C\n"
        "08:10,TEMP,stue,21.4,C\n"
        "08:15,TEMP,stue,21.6,C\n"
        "08:20,TEMP,stue,21.5,C\n"
        "08:25,TEMP,kjokken,20.8,C\n"
        "08:30,TEMP,kjokken,20.9,C\n"
        "08:35,TEMP,kjokken,20.8,C\n"
        "08:40,TEMP,stue,21.5,C\n"
        "08:45,TEMP,stue,21.4,C\n"
    ),
    "Repeterende tekst (sterk gevinst)": (
        "supernode, supernode, prefiksfri supernode! "
        "banana bandana banana bandana banana bandana! "
        "prefiksfri tekstkomprimering med supernoder slår sammen vanlige ord og "
        "tegnsekvenser til egne supersymboler. supernode og prefiksfri koding gir "
        "klart lavere bitlengde når mønstre gjentar seg i teksten. "
        "supernode, supernode, prefiksfri supernode! "
        "banana bandana banana bandana banana bandana! "
        "prefiksfri tekstkomprimering med supernoder slår sammen vanlige ord og "
        "tegnsekvenser til egne supersymboler."
    ),
    "Python-kode (strukturerte mønstre)": (
        "def encode_node(node, prefix, table):\n"
        "    if node.is_leaf:\n"
        "        table[node.symbol] = prefix\n"
        "        return table\n"
        "    encode_node(node.left, prefix + '0', table)\n"
        "    encode_node(node.right, prefix + '1', table)\n"
        "    return table\n\n"
        "def decode_node(node, bits, output):\n"
        "    if node.is_leaf:\n"
        "        output.append(node.symbol)\n"
        "        return output\n"
        "    return output\n"
    ),
    "Norsk fagtekst (kort avsnitt)": (
        "Prefiksfri tekstkomprimering bygger på prinsippet om at ingen kodeord er "
        "starten på et annet kodeord. Når vi kombinerer vanlige tegnpar som er, en, "
        "og, de, et og te til egne supersymboler i et kodingstre, kan vi redusere "
        "antall bits per opprinnelige tegn betydelig. Samtidig kan vi slå sammen de "
        "øverste nivåene i treet til en dekoder-supernode slik at dekoderen leser "
        "flere bits i ett eneste oppslag i stedet for å gå ett steg om gangen."
    ),
    "Skjev frekvensfordeling (payload vs. ordbok)": (
        "aaaaaaaaaaaaaabaaaaaaaaaaaacaaaaaaaaaaaabaaaaaaaaaaaaaa" * 4
    ),
    "Kort norsk setning (ordbok-overhead)": (
        "en enkel test av prefiksfri komprimering med korte ord og tegn."
    ),
    "Mange unike ord og tall (ordbok-tap)": (
        "Rapport #481: Bergen 14.05, Oslo 29.08, Tromsø 03.11, Bodø 19.02. "
        "Pris 745 kr, rabatt 18 %, kode ZX-902, kontakt post@eksempel.no."
    ),
    "Unike tegn / høy entropi (ingen gevinst)": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*()-_=+[]{}|;:,.<>?/~"
    ),
    "Tilfeldig nøkkelstreng (ingen gjentatte par)": (
        "q7X!m9K#p2L$v5R%t8W&y3N*b6H@c4J+f1D=g0S-z9A_u2E:w8P;k3M?"
    ),
}
