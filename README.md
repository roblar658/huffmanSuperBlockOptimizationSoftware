# Prefix-Free Supernode Text Compression — Visualization & Comparison (v5)

A standalone Python 3 and Tkinter application with zero external dependencies that visualizes all three interpretations of **prefix-free supernodes** and compares them directly against standard character-level Huffman coding. *(Note: the interactive desktop GUI is localized in Norwegian.)*

> 📄 **Technical Paper (PDF):** [Prefix-Free Supernode Text Compression: A Comparative Analysis Against Standard Huffman Coding](Prefix-Free%20Supernode%20Text%20Compression%20%28IEEE%20Paper%29.pdf)

## What's New in v5
- **Expanded merge budget (`0–200`):**
  - Maximum supersymbol merges increased from 35 to **200**, controlled via both a slider and a numeric `Spinbox`.
  - Continuously displays how many merges were actually applied to the input text (e.g., `brukt 64 (maks)` when no further repeated adjacent pairs exist).
  - Fast exact Huffman bit-length evaluation enables instant **Auto-optimize** (`Auto-optimaliser`) and responsive live updates all the way up to 200 merges.
- **Color-coded gain / loss / neutral indicators directly in the sample selector:**
  - The standard sample dropdown is replaced with a custom color-coded selector (`ColorSampleDropdown`) highlighting each benchmark in **green** (net gain), **red** (net loss / codebook overhead), or **neutral** (no color) alongside its percentage change.
  - The same color coding stays synchronized in the **Examples** comparison table (`2. Eksempler (gevinst)`), using Tk 8.6-safe `Treeview` tag styling.

## Theoretical Framework & Cost Model

The accompanying technical paper analyzes three complementary supernode mechanisms implemented in this framework:

1. **Block-Supernodes (Supersymbol Grouping):** Frequent non-overlapping adjacent token pairs ($f \ge 2$) are iteratively merged into composite supersymbols assigned to single leaf nodes in the Huffman tree. Whenever adjacent characters exhibit statistical dependence ($I(X_1; X_2) > 0$), pair grouping lowers the per-character entropy rate by half of their mutual information:
   $$\frac{1}{2} H(X_1, X_2) = H_1(X) - \frac{1}{2} I(X_1; X_2) \le H_1(X)$$
2. **Internal Huffman Supernodes (Bottom-Up Construction):** Every internal node formed during bottom-up construction acts as a supernode with weight $w(\text{supernode}) = w(\text{left}) + w(\text{right})$ and never emits a symbol itself. The resulting full binary tree achieves exact Kraft–McMillan equality:
   $$\sum_{i=1}^{|\Sigma|} 2^{-l_i} = 1$$
3. **Decoder Supernodes ($k$-Bit Lookup Tables / LUTs):** The top $k$ levels ($k \in \{2, 3, 4, 5\}$) of the coding tree are flattened into hierarchical lookup tables of $2^k$ entries. A codeword of length $l_i$ requires $\lceil l_i / k \rceil$ table lookups rather than $l_i$ bit-serial branches, reducing expected decoding work to $E[\text{lookups}] = \sum p_i \lceil l_i / k \rceil$ without altering a single bit of the compressed bitstream.

To evaluate block-supernodes fairly against standard Huffman coding, the cost model separates raw payload bits ($B_{\text{pay}}$) from total compressed size including canonical codebook overhead ($B_{\text{tot}}$):

$$B_{\text{cb}} = 16 + \sum_{s \in \Sigma} \left(16 + 8 \cdot \text{bytes}_{\text{UTF-8}}(s)\right), \qquad B_{\text{tot}} = B_{\text{pay}} + B_{\text{cb}}$$

By the **Minimum Description Length (MDL)** principle, an additional merge step is net beneficial only while payload reduction exceeds codebook growth ($-\Delta B_{\text{pay}} > \Delta B_{\text{cb}}$). Relative to standard Huffman, each benchmark is classified using $\Delta = B_{\text{std}} - B_{\text{blk}}$ and $\delta = 100 \cdot (\Delta / B_{\text{std}})$ as **Gain** ($\Delta > 0,\ |\delta| \ge 0.5\%$), **Loss** ($\Delta < 0,\ |\delta| \ge 0.5\%$), or **Neutral** ($|\delta| < 0.5\%$).

## Empirical Results Across All 13 Benchmarks

The tables and figures below reproduce the empirical measurements from the technical paper across all 13 built-in benchmark datasets in `src/themes.py` (computed with `src/core.py`). Positive percentages (`+`) indicate bit savings in favor of block-supernodes; negative percentages (`-`) indicate net expansion caused by codebook overhead. Every run is automatically verified to be strictly prefix-free and 100% lossless for both bit-serial tree decoding and $k$-bit LUT decoding.

### Outcome Classification (Table I in the Paper, $m = 10$)

| Category | Representative Benchmarks | Primary Mechanism |
| --- | --- | --- |
| 🟢 **Net Gain (Green)** | Server Log, DNA Motifs, JSON Records, HTML Table, CSV Sensor Log, Repetitive Prose, Python Code | Repeated multi-character tokens outweigh canonical codebook growth |
| 🔴 **Net Loss (Red)** | Norwegian Prose, Skewed Freq., Short Sentence, High-Diversity Text | Dictionary overhead $B_{\text{cb}}$ exceeds payload reduction at fixed $m = 10$ |
| ⚪ **Neutral (No color)** | Unique Charset, Random Key | No adjacent pair repeats ($f < 2$); $0$ merges occur |

![Fig. 1: Effective payload rate vs. Shannon entropy H1(X) and net total-bit gain/loss including codebook across all 13 benchmarks](figures/fig1_payload_and_gain.png)
*Fig. 1 (from the paper): (a) Effective payload rate (bits per original character) compared against first-order Shannon entropy $H_1(X)$ for standard Huffman and block-supernodes ($m = 10$ and optimal $m^*$); (b) Net total-bit gain or loss including canonical codebook overhead across all 13 benchmarks.*

### 1. Default Configuration (`max_merges = 10`, `k = 3`-bit LUT)

Summary (total size incl. codebook): **7 Net Gain**, **4 Net Loss (codebook overhead)**, **2 Neutral**.

| Benchmark Dataset | Chars | Raw UTF-8 (bits) | Used `m` | Std. Payload (bits) | Block Payload (bits) | Payload Change | Std. Total (bits) | Block Total (bits) | Total Change (incl. codebook) | Classification |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Server Log (repeated fields) | 510 | 4080 | 10 | 2483 | 2073 | +16.5% (+410) | 3507 | 3265 | +6.9% (+242) | 🟢 Net Gain |
| DNA Motifs | 480 | 3840 | 10 | 960 | 40 | +95.8% (+920) | 1072 | 280 | +73.9% (+792) | 🟢 Net Gain |
| JSON Records (structured keys) | 374 | 2992 | 10 | 1561 | 1193 | +23.6% (+368) | 2345 | 2153 | +8.2% (+192) | 🟢 Net Gain |
| HTML Table (repeated tags) | 388 | 3104 | 10 | 1481 | 831 | +43.9% (+650) | 2193 | 1863 | +15.0% (+330) | 🟢 Net Gain |
| CSV Sensor Log | 266 | 2128 | 10 | 1210 | 756 | +37.5% (+454) | 1994 | 1572 | +21.2% (+422) | 🟢 Net Gain |
| Repetitive Prose (strong gain) | 490 | 3952 | 10 | 2039 | 1597 | +21.7% (+442) | 2695 | 2629 | +2.4% (+66) | 🟢 Net Gain |
| Python Code (structured patterns) | 364 | 2912 | 10 | 1572 | 1188 | +24.4% (+384) | 2428 | 2372 | +2.3% (+56) | 🟢 Net Gain |
| Norwegian Prose (short passage) | 438 | 3568 | 10 | 1794 | 1711 | +4.6% (+83) | 2498 | 2751 | -10.1% (-253) | 🔴 Net Loss |
| Skewed Freq. (payload vs. codebook) | 220 | 1760 | 10 | 232 | 25 | +89.2% (+207) | 320 | 905 | -182.8% (-585) | 🔴 Net Loss |
| Short Sentence (codebook overhead) | 63 | 504 | 7 | 243 | 209 | +14.0% (+34) | 691 | 865 | -25.2% (-174) | 🔴 Net Loss |
| High-Diversity Text (codebook loss) | 130 | 1056 | 8 | 629 | 563 | +10.5% (+66) | 1613 | 1747 | -8.3% (-134) | 🔴 Net Loss |
| Unique Charset / High Entropy | 90 | 720 | 0 | 592 | 592 | +0.0% (+0) | 2768 | 2768 | +0.0% (+0) | ⚪ Neutral |
| Random Key String | 56 | 448 | 0 | 320 | 320 | +0.0% (+0) | 1584 | 1584 | +0.0% (+0) | ⚪ Neutral |

### 2. Auto-Optimized Merge Count (`0–200`, incl. Codebook, `k = 3`-bit LUT — Table II in the Paper)

Using **Auto-optimize** (`find_optimal_merges(..., include_codebook=True)`), the incremental search locates the global optimum $m^*$ minimizing total encoded size including the canonical codebook: **9 Net Gain**, **0 Net Loss**, **4 Neutral**. The *Max Payload Reduction* column additionally reports the best payload-only reduction (excluding codebook overhead).

| Benchmark Dataset | Optimal $m^*$ | Std. Total (bits) | Block Total (bits) | Total Change (incl. codebook) | Payload Change (at $m^*$) | Max Payload Reduction (excl. codebook) | 3-Bit LUT Lookups (Std. → Block) | Classification |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Server Log (repeated fields) | 48 | 3507 | 1873 | +46.6% (+1634) | +80.6% | +93.5% (`m=69`) | 1033 → 217 | 🟢 Net Gain |
| DNA Motifs | 11 | 1072 | 244 | +77.2% (+828) | +97.9% | +99.7% (`m=14`) | 480 → 20 | 🟢 Net Gain |
| JSON Records (structured keys) | 38 | 2345 | 1088 | +53.6% (+1257) | +85.1% | +95.6% (`m=48`) | 643 → 91 | 🟢 Net Gain |
| HTML Table (repeated tags) | 24 | 2193 | 1307 | +40.4% (+886) | +77.7% | +92.6% (`m=37`) | 561 → 141 | 🟢 Net Gain |
| CSV Sensor Log | 19 | 1994 | 1467 | +26.4% (+527) | +60.7% | +78.7% (`m=37`) | 499 → 198 | 🟢 Net Gain |
| Repetitive Prose (strong gain) | 8 | 2695 | 2591 | +3.9% (+104) | +16.9% | +85.7% (`m=110`) | 835 → 717 | 🟢 Net Gain |
| Python Code (structured patterns) | 33 | 2428 | 2161 | +11.0% (+267) | +56.2% | +79.4% (`m=66`) | 639 → 274 | 🟢 Net Gain |
| Norwegian Prose (short passage) | 0 | 2498 | 2498 | +0.0% (+0) | +0.0% | +30.8% (`m=64`) | 751 → 751 | ⚪ Neutral |
| Skewed Freq. (payload vs. codebook) | 1 | 320 | 224 | +30.0% (+96) | +44.8% | +89.2% (`m=10`) | 220 → 116 | 🟢 Net Gain |
| Short Sentence (codebook overhead) | 0 | 691 | 691 | +0.0% (+0) | +0.0% | +14.0% (`m=7`) | 101 → 101 | ⚪ Neutral |
| High-Diversity Text (codebook loss) | 1 | 1613 | 1603 | +0.6% (+10) | +2.9% | +10.5% (`m=8`) | 257 → 251 | 🟢 Net Gain |
| Unique Charset / High Entropy | 0 | 2768 | 2768 | +0.0% (+0) | +0.0% | +0.0% (`m=0`) | 232 → 232 | ⚪ Neutral |
| Random Key String | 0 | 1584 | 1584 | +0.0% (+0) | +0.0% | +0.0% (`m=0`) | 112 → 112 | ⚪ Neutral |

### 3. MDL Trade-Off Between Payload and Codebook Overhead (Fig. 2)

![Fig. 2: Minimum Description Length (MDL) trade-off between payload size, canonical codebook overhead, and total encoded size as a function of merges m](figures/fig2_mdl_tradeoff.png)
*Fig. 2 (from the paper): Minimum Description Length (MDL) trade-off between payload size $L_{\text{pay}}(m)$, canonical codebook overhead $L_{\text{cb}}(m)$, and total encoded size as a function of supersymbol merges $m$ for Server Log ($m^* = 48$, `1873` bits), JSON Records ($m^* = 38$, `1088` bits), and Norwegian Prose ($m^* = 0$, `2498` bits).*

### 4. Decoder Speedup & Hierarchical LUT Memory for $k \in \{2, 3, 4, 5\}$ (Fig. 3)

Across decoder strides $k \in \{2, 3, 4, 5\}$, flattened $k$-bit decoder supernodes reduce lookup operations by **up to 3.70×–4.39× at $k = 5$** compared to bit-by-bit tree traversal, with modest hierarchical table footprints ($N_{\text{tables}} \times 2^k$ entries):

![Fig. 3: Decoder supernode lookup reduction factor and hierarchical LUT memory growth for k = 2, 3, 4, 5](figures/fig3_lut_speedup_memory.png)
*Fig. 3 (from the paper): (a) Lookup reduction factor ($\times$ fewer operations vs. bit-by-bit traversal) compared to the ideal $k\times$ upper bound; (b) Total hierarchical LUT memory growth ($N_{\text{tables}} \cdot 2^k$ entries) at $m = 10$.*

| Benchmark Dataset ($m = 10$) | $k = 2$ (speedup / entries) | $k = 3$ (speedup / entries) | $k = 4$ (speedup / entries) | $k = 5$ (speedup / entries) |
| --- | ---: | ---: | ---: | ---: |
| Server Log (repeated fields) | 1.88× (`76` entries) | 2.52× (`96` entries) | 3.03× (`192` entries) | **3.70×** (`384` entries) |
| Python Code (structured patterns) | 1.79× (`84` entries) | 2.48× (`104` entries) | 2.87× (`208` entries) | **4.15×** (`256` entries) |
| Norwegian Prose (short passage) | 1.78× (`76` entries) | 2.52× (`88` entries) | 2.89× (`192` entries) | **3.94×** (`256` entries) |
| JSON Records (structured keys) | 1.81× (`68` entries) | 2.29× (`96` entries) | 3.05× (`160` entries) | **4.39×** (`96` entries) |

### 5. Breaking the 1-Bit/Char Floor & Unified Architecture (Fig. 4)

On *Skewed Freq.* ($n = 220$, $H_1(X) = 0.36$ bits/char), the results highlight both standard Huffman's 1-bit/character lower bound and how MDL optimization eliminates codebook bloat:

| Method (*Skewed Freq.*, $n = 220$) | Payload (bits) | Payload (bits/char) | Total incl. Codebook (bits) | Total (bits/char) | Change vs. Standard Huffman |
| --- | ---: | ---: | ---: | ---: | --- |
| First-order Shannon entropy $H_1(X)$ | 78.2 | 0.36 | — | — | Theoretical lower bound |
| Standard Huffman ($m = 0$) | 232 | 1.05 | 320 | 1.45 | Baseline |
| Block-Supernodes — Optimal ($m^* = 1$) | **128** | **0.58** | **224** | **1.02** | **+30.0%** (🟢 Net Gain) |
| Block-Supernodes — Aggressive ($m = 10$) | 25 | 0.11 | 905 | 4.11 | -182.8% (🔴 Net Loss) |

![Fig. 4: Breaking the 1-bit/character Huffman floor on Skewed Freq. and unified prefix-free supernode architecture](figures/fig4_breaking_floor_architecture.png)
*Fig. 4 (from the paper): (a) Breaking the 1-bit/character Huffman floor on Skewed Freq. ($m^* = 1$ achieves `0.58` bits/char payload and `1.02` bits/char total); (b) Unified prefix-free supernode architecture with a 4-entry $k = 2$ root LUT and verified Kraft equality ($2^{-1} + 2^{-2} + 2^{-3} + 2^{-3} = 1$).*

### Key Findings
- **Structured and repetitive text strongly favors block-supernodes:** DNA motifs (**+77.2%**), JSON records (**+53.6%**), server logs (**+46.6%**), HTML tables (**+40.4%**), and CSV sensor logs (**+26.4%**) achieve substantial net savings even with canonical codebook overhead included, while drastically reducing 3-bit LUT lookups (e.g., `1033 → 217` on Server Log and `480 → 20` on DNA Motifs).
- **MDL optimization automatically prevents codebook overhead:** On short or highly skewed inputs, aggressive merging inflates $B_{\text{cb}}$ faster than $B_{\text{pay}}$ shrinks (e.g., *Skewed Freq.* improves from `-182.8%` at $m = 10$ to `+30.0%` at $m^* = 1$ while breaking the 1-bit/char payload floor at `0.58` bits/char). Auto-optimization eliminates net losses (`0` losses) across all 13 benchmarks.
- **Compounded decoding speedup:** Across $k \in \{2, 3, 4, 5\}$, $k$-bit decoder supernodes reduce lookup operations by up to **3.7×–4.4× at $k = 5$** without modifying the compressed bitstream, while maintaining strict prefix-freedom and 100% lossless round-trip verification.

## Running the Application

```bash
python main.py
```

On Windows, you can also double-click `start_windows.bat`.

## Unit Tests

```bash
python -m unittest discover -s tests -v
```
