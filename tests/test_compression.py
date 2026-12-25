"""Automatiserte enhetstester for prefiksfri supernode-komprimering, gevinst-highlight og kontrast."""

import unittest

from collections import Counter

from src.core import (
    MAX_MERGES_LIMIT,
    analyze_text,
    build_text_report,
    classify_gain,
    evaluate_sample_quick,
    find_optimal_merges,
    huffman_payload_bits,
    safe_tk_text,
    verify_prefix_free,
)
from src.themes import SAMPLE_TEXTS, THEMES


def _hex_to_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        for c in rgb
    ]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_ratio(fg: str, bg: str) -> float:
    l1 = _hex_to_luminance(fg)
    l2 = _hex_to_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


class TestSupernodeCompression(unittest.TestCase):
    def test_all_sample_texts_lossless_and_prefix_free(self) -> None:
        for name, text in SAMPLE_TEXTS.items():
            for k in (2, 3, 4, 5):
                bundle = analyze_text(text, max_merges=10, lut_k=k)
                with self.subTest(sample=name, k=k):
                    self.assertTrue(bundle.standard.is_prefix_free)
                    self.assertTrue(bundle.block.is_prefix_free)
                    self.assertTrue(bundle.standard.tree_decoded_ok)
                    self.assertTrue(bundle.standard.lut_decoded_ok)
                    self.assertTrue(bundle.block.tree_decoded_ok)
                    self.assertTrue(bundle.block.lut_decoded_ok)

    def test_samples_cover_gain_loss_and_neutral(self) -> None:
        evals = [
            evaluate_sample_quick(name, text, max_merges=10)
            for name, text in SAMPLE_TEXTS.items()
        ]
        statuses = {ev.total_status for ev in evals}
        self.assertIn("gain", statuses)
        self.assertIn("loss", statuses)
        self.assertIn("neutral", statuses)

    def test_classify_gain_thresholds(self) -> None:
        self.assertEqual(classify_gain(1000, 900)[0], "gain")
        self.assertEqual(classify_gain(1000, 1100)[0], "loss")
        self.assertEqual(classify_gain(1000, 1000)[0], "neutral")
        self.assertEqual(classify_gain(1000, 998)[0], "neutral")

    def test_single_character_and_repeated_single_char(self) -> None:
        for text in ("x", "aaaaaaaaaaaa", "  "):
            bundle = analyze_text(text, max_merges=10, lut_k=4)
            self.assertTrue(bundle.standard.tree_decoded_ok)
            self.assertTrue(bundle.standard.lut_decoded_ok)
            self.assertTrue(bundle.block.tree_decoded_ok)
            self.assertTrue(bundle.block.lut_decoded_ok)

    def test_non_bmp_emoji_and_null_sanitization(self) -> None:
        raw = "Hei 🚀 verden\x00!"
        safe = safe_tk_text(raw)
        for ch in safe:
            self.assertLessEqual(ord(ch), 0xFFFF)
            self.assertNotEqual(ord(ch), 0)
        bundle = analyze_text(raw, max_merges=4, lut_k=3)
        self.assertTrue(bundle.standard.tree_decoded_ok)
        self.assertTrue(bundle.block.lut_decoded_ok)

    def test_deep_alphabet_no_recursion_crash(self) -> None:
        text = "".join(chr(0x20 + i) * ((i % 7) + 1) for i in range(450))
        bundle = analyze_text(text, max_merges=8, lut_k=4)
        self.assertTrue(bundle.standard.tree_decoded_ok)
        self.assertTrue(bundle.standard.lut_decoded_ok)
        self.assertTrue(bundle.block.tree_decoded_ok)
        self.assertTrue(bundle.block.lut_decoded_ok)
        self.assertTrue(verify_prefix_free(bundle.block.codes))

    def test_auto_optimizer_never_worse_than_zero_merges(self) -> None:
        for text in SAMPLE_TEXTS.values():
            best_m, best_cost = find_optimal_merges(
                text, max_candidate=20, include_codebook=True
            )
            baseline = analyze_text(text, max_merges=0, lut_k=3).block.total_bits
            self.assertLessEqual(best_cost, baseline)
            self.assertGreaterEqual(best_m, 0)

    def test_report_generation(self) -> None:
        first_txt = next(iter(SAMPLE_TEXTS.values()))
        bundle = analyze_text(first_txt, 10, 3)
        rep = build_text_report(bundle)
        self.assertIn("Vanlig Huffman", rep)
        self.assertIn("Blokk-supernoder", rep)

    def test_theme_contrast_meets_wcag_aa(self) -> None:
        pairs = [
            ("text", "bg"),
            ("text", "panel"),
            ("text", "panel_alt"),
            ("text_muted", "panel"),
            ("accent_fg", "accent"),
            ("leaf_fg", "leaf_fill"),
            ("super_leaf_fg", "super_leaf_fill"),
            ("internal_fg", "internal_fill"),
            ("highlight_fg", "highlight_fill"),
            ("ok_fg", "ok_bg"),
            ("gain_fg", "gain_bg"),
            ("loss_fg", "loss_bg"),
            ("neutral_fg", "neutral_bg"),
            ("bit_win_fg", "bit_win_bg"),
        ]
        for theme_name, palette in THEMES.items():
            for fg_k, bg_k in pairs:
                ratio = _contrast_ratio(palette[fg_k], palette[bg_k])
                with self.subTest(theme=theme_name, pair=f"{fg_k}/{bg_k}"):
                    self.assertGreaterEqual(
                        ratio,
                        4.5,
                        f"Lav kontrast ({ratio:.2f}) for {theme_name} {fg_k}/{bg_k}",
                    )

    def test_high_merge_limit_and_exact_fast_payload(self) -> None:
        self.assertGreaterEqual(MAX_MERGES_LIMIT, 200)
        rep_txt = SAMPLE_TEXTS["Repeterende tekst (sterk gevinst)"]
        bundle = analyze_text(rep_txt, max_merges=200, lut_k=3)
        self.assertGreater(len(bundle.merge_history), 60)
        self.assertTrue(bundle.block.tree_decoded_ok)
        self.assertTrue(bundle.block.lut_decoded_ok)
        self.assertEqual(
            huffman_payload_bits(Counter(bundle.block.tokens)),
            bundle.block.payload_bits,
        )
        self.assertEqual(
            huffman_payload_bits(Counter(bundle.standard.tokens)),
            bundle.standard.payload_bits,
        )


if __name__ == "__main__":
    unittest.main()
