"""Kjernelogikk for prefiksfri komprimering med supernoder og vanlig Huffman.

Implementerer:
- Vanlig Huffman-koding på tegnnivå med iterativ traversering og steglogg.
- Blokk-supernoder gjennom iterativ sammenslåing av hyppige nabopar til supersymboler.
- Flate dekoder-supernoder bygget som hierarkiske oppslagstabeller for flerbitt-oppslag.
- Tapsfri rundtur-verifisering for både tredekoding og tabell-dekoding.
- Gevinst-klassifisering (gevinst, tap, nøytral) og hurtig sammenligning av eksempler.
"""

from __future__ import annotations

import heapq
import math
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


MAX_MERGES_LIMIT = 200
MIN_LUT_K = 2
MAX_LUT_K = 5


def safe_tk_text(text: str) -> str:
    """Erstatter tegn utenfor BMP som kan få eldre Tcl/Tk til å krasje."""
    out: List[str] = []
    for ch in text:
        code = ord(ch)
        if code > 0xFFFF:
            out.append(f"[U+{code:X}]")
        elif code == 0:
            out.append("␀")
        else:
            out.append(ch)
    return "".join(out)


def format_symbol(sym: str) -> str:
    """Gjør usynlige blanktegn, linjeskift og spesialtegn tydelige i visning."""
    cleaned = safe_tk_text(sym)
    replaced = (
        cleaned.replace(" ", "␣")
        .replace("\n", "↵")
        .replace("\t", "⇥")
        .replace("\r", "␍")
    )
    return f"'{replaced}'"


def classify_gain(
    baseline_bits: int, candidate_bits: int, neutral_pct: float = 0.5
) -> Tuple[str, int, float]:
    """Returnerer ('gain' | 'loss' | 'neutral', sparte_bits, prosent)."""
    diff = baseline_bits - candidate_bits
    pct = (diff / max(1, baseline_bits)) * 100.0
    if diff == 0 or abs(pct) < neutral_pct:
        return "neutral", diff, pct
    if diff > 0:
        return "gain", diff, pct
    return "loss", diff, pct


@dataclass
class TreeNode:
    """Node i et binært prefiksfritt kodingstre."""

    node_id: int
    weight: int
    symbol: Optional[str] = None
    left: Optional["TreeNode"] = None
    right: Optional["TreeNode"] = None
    code: str = ""

    @property
    def is_leaf(self) -> bool:
        return self.left is None and self.right is None

    @property
    def is_supersymbol(self) -> bool:
        return self.symbol is not None and len(self.symbol) > 1


@dataclass
class MergeStep:
    """Øyeblikksbilde av skogen i ett steg av bunn-opp Huffman-bygging."""

    step_index: int
    description: str
    forest: List[TreeNode]
    highlighted_ids: List[int] = field(default_factory=list)
    new_supernode_id: Optional[int] = None


@dataclass
class LutEntry:
    """Én rad i en dekoder-supernode (oppslagstabell)."""

    bit_pattern: str
    entry_type: str
    symbol: Optional[str]
    target_table_id: Optional[int]
    bits_used: int
    leftover_bits: str


@dataclass
class LutTable:
    """En dekoder-supernode som slår sammen flere nivåer i kodingstreet."""

    table_id: int
    prefix_path: str
    k_bits: int
    entries: List[LutEntry]


@dataclass
class LutDecodeEvent:
    """Ett oppslag i simulert flerbitt-dekoding."""

    step_num: int
    table_id: int
    bit_pos: int
    window_bits: str
    entry_index: int
    bits_used: int
    action: str
    symbol: Optional[str]
    decoded_prefix_len: int


@dataclass
class CodingResult:
    """Samlet resultat for én prefiksfri kodemetode."""

    name: str
    tokens: List[str]
    root: TreeNode
    codes: Dict[str, str]
    steps: List[MergeStep]
    bitstream: str
    payload_bits: int
    codebook_bits: int
    total_bits: int
    avg_bits_per_char: float
    avg_bits_per_token: float
    tree_height: int
    leaf_count: int
    internal_supernode_count: int
    lut_tables: Dict[int, LutTable]
    lut_root_id: int
    lut_lookups: int
    lut_trace: List[LutDecodeEvent]
    tree_decoded_ok: bool
    lut_decoded_ok: bool
    is_prefix_free: bool


@dataclass
class AnalysisBundle:
    """Komplett sammenligningsgrunnlag mellom vanlig Huffman og supernode-metoder."""

    raw_text: str
    raw_char_count: int
    raw_utf8_bits: int
    entropy_char_bits: float
    entropy_total_bits: float
    standard: CodingResult
    block: CodingResult
    merge_history: List[Tuple[str, str, str, int]]
    lut_k: int


@dataclass
class SampleEvaluation:
    """Kompakt resultat for sammenligning av eksempeltekster med gevinststatus."""

    name: str
    char_count: int
    merges_used: int
    std_payload: int
    blk_payload: int
    std_total: int
    blk_total: int
    payload_status: str
    payload_diff: int
    payload_pct: float
    total_status: str
    total_diff: int
    total_pct: float


def compute_entropy(tokens: List[str]) -> float:
    """Beregner Shannon-entropi per token i bits."""
    total = len(tokens)
    if total == 0:
        return 0.0
    counts = Counter(tokens)
    entropy = 0.0
    for freq in counts.values():
        prob = freq / total
        entropy -= prob * math.log2(prob)
    return entropy


def verify_prefix_free(codes: Dict[str, str]) -> bool:
    """Verifiserer at ingen kodeord er prefiks til et annet kodeord."""
    if len(codes) <= 1:
        return True
    code_list = sorted(codes.values())
    for i in range(len(code_list) - 1):
        if code_list[i + 1].startswith(code_list[i]):
            return False
    return True


def compute_tree_stats(root: Optional[TreeNode]) -> Tuple[int, int, int]:
    """Iterativ beregning av maksimal dybde, antall løv og antall interne supernoder."""
    if root is None:
        return 0, 0, 0
    max_depth = 0
    leaves = 0
    internals = 0
    stack: List[Tuple[TreeNode, int]] = [(root, 0)]
    while stack:
        node, depth = stack.pop()
        if depth > max_depth:
            max_depth = depth
        if node.is_leaf:
            leaves += 1
        else:
            internals += 1
            if node.right is not None:
                stack.append((node.right, depth + 1))
            if node.left is not None:
                stack.append((node.left, depth + 1))
    return max_depth, leaves, internals


def assign_codes(root: Optional[TreeNode]) -> Dict[str, str]:
    """Iterativ tildeling av prefiksfrie binærkoder uten rekursjonsgrense."""
    codes: Dict[str, str] = {}
    if root is None:
        return codes
    if root.is_leaf and root.symbol is not None:
        root.code = "0"
        codes[root.symbol] = "0"
        return codes

    stack: List[Tuple[TreeNode, str]] = [(root, "")]
    while stack:
        node, prefix = stack.pop()
        node.code = prefix
        if node.is_leaf and node.symbol is not None:
            codes[node.symbol] = prefix
        else:
            if node.right is not None:
                stack.append((node.right, prefix + "1"))
            if node.left is not None:
                stack.append((node.left, prefix + "0"))
    return codes


def build_huffman_with_steps(
    tokens: List[str],
    record_steps: bool = True,
) -> Tuple[TreeNode, Dict[str, str], List[MergeStep]]:
    """Bygger optimalt Huffman-tre og tar valgfritt vare på sammenslåingsstegene."""
    if not tokens:
        raise ValueError("Kan ikke bygge Huffman-tre uten tokens.")

    counts = Counter(tokens)
    uid = 0
    heap: List[Tuple[int, int, TreeNode]] = []
    for sym, freq in sorted(counts.items(), key=lambda kv: (kv[1], kv[0])):
        node = TreeNode(node_id=uid, weight=freq, symbol=sym)
        heapq.heappush(heap, (freq, uid, node))
        uid += 1

    steps: List[MergeStep] = []

    def current_forest_sorted() -> List[TreeNode]:
        items = sorted(heap, key=lambda x: (x[0], x[1]))
        return [item[2] for item in items]

    if len(heap) == 1:
        only_node = heap[0][2]
        codes = assign_codes(only_node)
        if record_steps:
            steps.append(
                MergeStep(
                    step_index=0,
                    description=(
                        f"Kun ett unikt symbol ({format_symbol(only_node.symbol or '')}, "
                        f"vekt {only_node.weight}). Tildeles kodeord '0'."
                    ),
                    forest=[only_node],
                    highlighted_ids=[only_node.node_id],
                )
            )
        return only_node, codes, steps

    if record_steps:
        initial_forest = current_forest_sorted()
        steps.append(
            MergeStep(
                step_index=0,
                description=(
                    f"Starttilstand: {len(initial_forest)} løvnoder sortert etter vekt. "
                    f"De to nodene med lavest vekt er klare til sammenslåing."
                ),
                forest=list(initial_forest),
                highlighted_ids=[
                    initial_forest[0].node_id,
                    initial_forest[1].node_id,
                ],
            )
        )

    step_num = 1
    while len(heap) > 1:
        w1, _, left = heapq.heappop(heap)
        w2, _, right = heapq.heappop(heap)
        merged = TreeNode(
            node_id=uid,
            weight=w1 + w2,
            symbol=None,
            left=left,
            right=right,
        )
        uid += 1
        heapq.heappush(heap, (merged.weight, merged.node_id, merged))

        if record_steps:
            left_lbl = (
                format_symbol(left.symbol)
                if left.symbol is not None
                else f"Supernode(w={left.weight})"
            )
            right_lbl = (
                format_symbol(right.symbol)
                if right.symbol is not None
                else f"Supernode(w={right.weight})"
            )
            forest_now = current_forest_sorted()
            desc = (
                f"Steg {step_num}: Slår sammen {left_lbl} (vekt {w1}) og {right_lbl} (vekt {w2}) "
                f"til ny intern SUPERNODE (vekt {merged.weight}). "
                f"Gjenværende trær i skogen: {len(forest_now)}."
            )
            steps.append(
                MergeStep(
                    step_index=step_num,
                    description=desc,
                    forest=list(forest_now),
                    highlighted_ids=[left.node_id, right.node_id, merged.node_id],
                    new_supernode_id=merged.node_id,
                )
            )
        step_num += 1

    root = heap[0][2]
    codes = assign_codes(root)
    return root, codes, steps


def _single_merge_pass(
    tokens: List[str],
) -> Optional[Tuple[List[str], Tuple[str, str, str, int]]]:
    """Utfører én sammenslåingsrunde for hyppigste ikke-overlappende nabopar."""
    n = len(tokens)
    if n < 2:
        return None
    pair_counts: Counter = Counter()
    last_seen: Dict[Tuple[str, str], int] = {}
    for i in range(n - 1):
        pair = (tokens[i], tokens[i + 1])
        if last_seen.get(pair, -2) == i - 1:
            continue
        pair_counts[pair] += 1
        last_seen[pair] = i

    if not pair_counts:
        return None

    best_pair, best_freq = max(
        pair_counts.items(),
        key=lambda kv: (kv[1], len(kv[0][0]) + len(kv[0][1]), kv[0]),
    )
    if best_freq < 2:
        return None

    p0, p1 = best_pair
    merged_sym = p0 + p1
    new_tokens: List[str] = []
    i = 0
    while i < n:
        if i < n - 1 and tokens[i] == p0 and tokens[i + 1] == p1:
            new_tokens.append(merged_sym)
            i += 2
        else:
            new_tokens.append(tokens[i])
            i += 1
    return new_tokens, (p0, p1, merged_sym, best_freq)


def merge_supersymbols(
    text: str, max_merges: int
) -> Tuple[List[str], List[Tuple[str, str, str, int]]]:
    """Slår sammen hyppigste ikke-overlappende nabopar til blokk-supersymboler."""
    clamped = max(0, min(MAX_MERGES_LIMIT, int(max_merges)))
    tokens = list(text)
    history: List[Tuple[str, str, str, int]] = []

    for _ in range(clamped):
        res = _single_merge_pass(tokens)
        if res is None:
            break
        tokens, record = res
        history.append(record)

    return tokens, history


def decode_tree(bitstream: str, root: TreeNode) -> str:
    """Dekoder bitstrøm ved klassisk bit-for-bit tretraversering."""
    if not bitstream:
        return ""
    if root.is_leaf:
        sym = root.symbol or ""
        return sym * len(bitstream)

    out: List[str] = []
    curr = root
    for bit in bitstream:
        curr = curr.left if bit == "0" else curr.right
        if curr is None:
            raise ValueError("Ugyldig bitstrøm under tredekoding.")
        if curr.is_leaf:
            out.append(curr.symbol or "")
            curr = root
    return "".join(out)


def build_lut_hierarchy(root: TreeNode, k_bits: int) -> Tuple[Dict[int, LutTable], int]:
    """Iterativ bygging av hierarkiske oppslagstabeller uten rekursjonsgrense."""
    k = max(MIN_LUT_K, min(MAX_LUT_K, int(k_bits)))
    tables: Dict[int, LutTable] = {}
    node_to_table_id: Dict[int, int] = {root.node_id: 0}
    queue: List[Tuple[TreeNode, int, str]] = [(root, 0, "")]
    next_id = 1
    total_entries = 1 << k
    head = 0

    while head < len(queue):
        start_node, tid, prefix_path = queue[head]
        head += 1
        entries: List[LutEntry] = []

        if start_node.is_leaf:
            for val in range(total_entries):
                pattern = format(val, f"0{k}b")
                entries.append(
                    LutEntry(
                        bit_pattern=pattern,
                        entry_type="SYMBOL",
                        symbol=start_node.symbol,
                        target_table_id=None,
                        bits_used=1,
                        leftover_bits=pattern[1:],
                    )
                )
            tables[tid] = LutTable(tid, prefix_path, k, entries)
            continue

        for val in range(total_entries):
            pattern = format(val, f"0{k}b")
            curr: Optional[TreeNode] = start_node
            bits_used = 0
            for bit in pattern:
                if curr is None or curr.is_leaf:
                    break
                curr = curr.left if bit == "0" else curr.right
                bits_used += 1
                if curr is None or curr.is_leaf:
                    break

            if curr is not None and curr.is_leaf:
                entries.append(
                    LutEntry(
                        bit_pattern=pattern,
                        entry_type="SYMBOL",
                        symbol=curr.symbol,
                        target_table_id=None,
                        bits_used=bits_used,
                        leftover_bits=pattern[bits_used:],
                    )
                )
            elif curr is not None:
                if curr.node_id not in node_to_table_id:
                    node_to_table_id[curr.node_id] = next_id
                    queue.append((curr, next_id, prefix_path + pattern))
                    next_id += 1
                sub_tid = node_to_table_id[curr.node_id]
                entries.append(
                    LutEntry(
                        bit_pattern=pattern,
                        entry_type="SUBNODE",
                        symbol=None,
                        target_table_id=sub_tid,
                        bits_used=k,
                        leftover_bits="",
                    )
                )

        tables[tid] = LutTable(tid, prefix_path, k, entries)

    return tables, 0


def simulate_lut_decoding(
    bitstream: str,
    tables: Dict[int, LutTable],
    root_tid: int,
    k_bits: int,
    max_trace: int = 120,
) -> Tuple[int, List[LutDecodeEvent], str]:
    """Dekoder hele bitstrømmen via dekoder-supernoder og logger de første stegene."""
    k = max(MIN_LUT_K, min(MAX_LUT_K, int(k_bits)))
    pos = 0
    n = len(bitstream)
    curr_tid = root_tid
    lookups = 0
    trace: List[LutDecodeEvent] = []
    decoded_parts: List[str] = []
    decoded_len = 0

    while pos < n:
        window = bitstream[pos : pos + k]
        if len(window) < k:
            window = window.ljust(k, "0")
        idx = int(window, 2)
        entry = tables[curr_tid].entries[idx]
        lookups += 1

        if entry.entry_type == "SYMBOL":
            sym = entry.symbol or ""
            decoded_parts.append(sym)
            decoded_len += len(sym)
            if len(trace) < max_trace:
                trace.append(
                    LutDecodeEvent(
                        step_num=lookups,
                        table_id=curr_tid,
                        bit_pos=pos,
                        window_bits=window,
                        entry_index=idx,
                        bits_used=entry.bits_used,
                        action=f"Dekodet {format_symbol(sym)} (brukte {entry.bits_used} bit)",
                        symbol=sym,
                        decoded_prefix_len=decoded_len,
                    )
                )
            pos += entry.bits_used
            curr_tid = root_tid
        else:
            next_tid = (
                entry.target_table_id
                if entry.target_table_id is not None
                else root_tid
            )
            if len(trace) < max_trace:
                trace.append(
                    LutDecodeEvent(
                        step_num=lookups,
                        table_id=curr_tid,
                        bit_pos=pos,
                        window_bits=window,
                        entry_index=idx,
                        bits_used=entry.bits_used,
                        action=f"Hopp til under-supernode T{next_tid} (brukte {entry.bits_used} bit)",
                        symbol=None,
                        decoded_prefix_len=decoded_len,
                    )
                )
            pos += entry.bits_used
            curr_tid = next_tid

    return lookups, trace, "".join(decoded_parts)


def huffman_payload_bits(counts: Counter) -> int:
    """Beregner eksakt Huffman-bitlengde fra frekvenstabell uten å bygge treobjekter."""
    if not counts:
        return 0
    if len(counts) == 1:
        return next(iter(counts.values()))
    heap = list(counts.values())
    heapq.heapify(heap)
    total_bits = 0
    while len(heap) > 1:
        w = heapq.heappop(heap) + heapq.heappop(heap)
        total_bits += w
        heapq.heappush(heap, w)
    return total_bits


def estimate_codebook_bits(codes) -> int:
    """Estimerer lagringsplass i bits for en enkel kanonisk ordbok."""
    bits = 16
    for sym in codes:
        sym_bytes = len(sym.encode("utf-8"))
        bits += 8 + (sym_bytes * 8) + 8
    return bits


def run_coding_pipeline(
    name: str,
    tokens: List[str],
    expected_text: str,
    lut_k: int,
) -> CodingResult:
    """Kjører bygging, koding, tabellgenerering og tapsfri kontroll."""
    k = max(MIN_LUT_K, min(MAX_LUT_K, int(lut_k)))
    root, codes, steps = build_huffman_with_steps(tokens, record_steps=True)
    bitstream = "".join(codes[t] for t in tokens)
    payload_bits = len(bitstream)
    codebook_bits = estimate_codebook_bits(codes)
    total_bits = payload_bits + codebook_bits
    height, leaves, internals = compute_tree_stats(root)
    lut_tables, lut_root_id = build_lut_hierarchy(root, k)
    lut_lookups, lut_trace, lut_decoded = simulate_lut_decoding(
        bitstream, lut_tables, lut_root_id, k
    )
    tree_decoded = decode_tree(bitstream, root)
    raw_char_count = max(1, len(expected_text))

    return CodingResult(
        name=name,
        tokens=tokens,
        root=root,
        codes=codes,
        steps=steps,
        bitstream=bitstream,
        payload_bits=payload_bits,
        codebook_bits=codebook_bits,
        total_bits=total_bits,
        avg_bits_per_char=payload_bits / raw_char_count,
        avg_bits_per_token=payload_bits / max(1, len(tokens)),
        tree_height=height,
        leaf_count=leaves,
        internal_supernode_count=internals,
        lut_tables=lut_tables,
        lut_root_id=lut_root_id,
        lut_lookups=lut_lookups,
        lut_trace=lut_trace,
        tree_decoded_ok=(tree_decoded == expected_text),
        lut_decoded_ok=(lut_decoded == expected_text),
        is_prefix_free=verify_prefix_free(codes),
    )


def analyze_text(text: str, max_merges: int, lut_k: int) -> AnalysisBundle:
    """Analyserer og sammenligner vanlig Huffman med supernode-komprimering."""
    if not text:
        raise ValueError("Teksten kan ikke være tom.")
    k = max(MIN_LUT_K, min(MAX_LUT_K, int(lut_k)))
    merges = max(0, min(MAX_MERGES_LIMIT, int(max_merges)))

    raw_chars = list(text)
    raw_char_count = len(raw_chars)
    raw_utf8_bits = len(text.encode("utf-8")) * 8
    ent_char = compute_entropy(raw_chars)
    ent_total = ent_char * raw_char_count

    standard = run_coding_pipeline("Vanlig Huffman", raw_chars, text, k)
    block_tokens, merge_history = merge_supersymbols(text, merges)
    block = run_coding_pipeline("Blokk-supernoder", block_tokens, text, k)

    return AnalysisBundle(
        raw_text=text,
        raw_char_count=raw_char_count,
        raw_utf8_bits=raw_utf8_bits,
        entropy_char_bits=ent_char,
        entropy_total_bits=ent_total,
        standard=standard,
        block=block,
        merge_history=merge_history,
        lut_k=k,
    )


def evaluate_sample_quick(name: str, text: str, max_merges: int) -> SampleEvaluation:
    """Hurtig evaluering av ett eksempel for gevinst-oversikten."""
    raw_chars = list(text)
    std_counts = Counter(raw_chars)
    std_pay = huffman_payload_bits(std_counts)
    std_tot = std_pay + estimate_codebook_bits(std_counts)

    blk_tokens, history = merge_supersymbols(text, max_merges)
    blk_counts = Counter(blk_tokens)
    blk_pay = huffman_payload_bits(blk_counts)
    blk_tot = blk_pay + estimate_codebook_bits(blk_counts)

    p_stat, p_diff, p_pct = classify_gain(std_pay, blk_pay)
    t_stat, t_diff, t_pct = classify_gain(std_tot, blk_tot)

    return SampleEvaluation(
        name=name,
        char_count=len(raw_chars),
        merges_used=len(history),
        std_payload=std_pay,
        blk_payload=blk_pay,
        std_total=std_tot,
        blk_total=blk_tot,
        payload_status=p_stat,
        payload_diff=p_diff,
        payload_pct=p_pct,
        total_status=t_stat,
        total_diff=t_diff,
        total_pct=t_pct,
    )


def find_optimal_merges(
    text: str,
    max_candidate: int = MAX_MERGES_LIMIT,
    include_codebook: bool = True,
) -> Tuple[int, int]:
    """Inkrementelt søk etter antall sammenslåinger som gir lavest bitkostnad."""
    if not text:
        return 0, 0
    limit = max(0, min(MAX_MERGES_LIMIT, int(max_candidate)))
    tokens = list(text)

    def eval_cost(curr_tokens: List[str]) -> int:
        counts = Counter(curr_tokens)
        payload = huffman_payload_bits(counts)
        return payload + (estimate_codebook_bits(counts) if include_codebook else 0)

    best_m = 0
    best_bits = eval_cost(tokens)

    for m in range(1, limit + 1):
        res = _single_merge_pass(tokens)
        if res is None:
            break
        tokens, _ = res
        cost = eval_cost(tokens)
        if cost < best_bits:
            best_bits = cost
            best_m = m

    return best_m, best_bits


def build_text_report(bundle: AnalysisBundle) -> str:
    """Lager en ren tekstlig sammendragsrapport for eksport."""
    std = bundle.standard
    blk = bundle.block
    raw = max(1, bundle.raw_utf8_bits)
    std_saved = (1.0 - std.payload_bits / raw) * 100.0
    blk_saved = (1.0 - blk.payload_bits / raw) * 100.0
    diff_payload = std.payload_bits - blk.payload_bits
    diff_total = std.total_bits - blk.total_bits
    speedup_std = std.payload_bits / max(1, std.lut_lookups)
    speedup_blk = blk.payload_bits / max(1, blk.lut_lookups)

    lines = [
        "RAPPORT: PREFIKSFRI SUPERNODE-KOMPRIMERING VS. VANLIG HUFFMAN",
        "=" * 64,
        f"Tekstlengde:                  {bundle.raw_char_count} tegn ({bundle.raw_utf8_bits} bit UTF-8)",
        f"Shannon tegn-entropi:         {bundle.entropy_char_bits:.3f} bit/tegn ({bundle.entropy_total_bits:.1f} bit)",
        f"Supersymbol-sammenslåinger:   {len(bundle.merge_history)}",
        f"Dekoder-supernode (k):        {bundle.lut_k} bits per oppslag",
        "",
        "RESULTATER",
        "-" * 64,
        f"Vanlig Huffman payload:       {std.payload_bits} bit ({std.avg_bits_per_char:.3f} bit/tegn, {std_saved:+.1f} % vs. rå)",
        f"Vanlig Huffman inkl. ordbok:  {std.total_bits} bit (ordbok {std.codebook_bits} bit)",
        f"Blokk-supernoder payload:     {blk.payload_bits} bit ({blk.avg_bits_per_char:.3f} bit/tegn, {blk_saved:+.1f} % vs. rå)",
        f"Blokk-supernoder inkl. ordbok:{blk.total_bits} bit (ordbok {blk.codebook_bits} bit)",
        f"Differanse ren bitstrøm:      {diff_payload:+d} bit i favør blokk-supernoder",
        f"Differanse inkl. ordbok:      {diff_total:+d} bit",
        "",
        "DEKODINGSHASTIGHET (OPPSLAG)",
        "-" * 64,
        f"Vanlig Huffman:               {std.payload_bits} bit-steg -> {std.lut_lookups} oppslag ({speedup_std:.2f}x færre)",
        f"Blokk-supernoder:             {blk.payload_bits} bit-steg -> {blk.lut_lookups} oppslag ({speedup_blk:.2f}x færre)",
        "",
        "VERIFISERING",
        "-" * 64,
        f"Vanlig Huffman prefiksfri / tapsfri (tre & LUT): {std.is_prefix_free} / {std.tree_decoded_ok} & {std.lut_decoded_ok}",
        f"Blokk-supernoder prefiksfri / tapsfri (tre & LUT): {blk.is_prefix_free} / {blk.tree_decoded_ok} & {blk.lut_decoded_ok}",
    ]
    return "\n".join(lines)
