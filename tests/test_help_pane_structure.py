# -*- coding: utf-8 -*-
"""
Unit test verifying the schema, AST integrity, and 6 standardized subsections for all 7 tabs in components/help_pane.py.
"""
import ast
import unittest
from pathlib import Path

from components.help_pane import HELP_TOPICS, search_help_topics, _help_search_corpus


class TestHelpPaneStructure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.file_path = Path(__file__).parent.parent / "components" / "help_pane.py"
        cls.content = cls.file_path.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.content)

    def test_help_topics_count(self):
        self.assertEqual(len(HELP_TOPICS), 7, "HELP_TOPICS should have exactly 7 chapters")

    def test_search_indexing(self):
        corpus = _help_search_corpus()
        self.assertEqual(len(corpus), 7, "Corpus index should cover all 7 chapters")
        for i in range(1, 8):
            chapter_key = f"Phân hệ {i}"
            self.assertIn(chapter_key, corpus)
            self.assertGreater(len(corpus[chapter_key]), 500, f"Chapter {chapter_key} corpus should be substantial")

    def test_search_functionality(self):
        results = search_help_topics("Tikhonov")
        self.assertTrue(any(ch == "Phân hệ 2" for ch, _ in results))

        results_weibull = search_help_topics("Weibull")
        self.assertTrue(any(ch == "Phân hệ 3" for ch, _ in results_weibull))

        results_rsabe = search_help_topics("RSABE")
        self.assertTrue(any(ch == "Phân hệ 7" for ch, _ in results_rsabe))

    def test_seven_tab_functions_exist_and_have_six_sections(self):
        expected_prefixes = [
            "1. Hướng dẫn Thao tác",
            "2. Tóm tắt Lý thuyết",
            "3. Phương trình Toán học & Giải thích Biến số",
            "4. Thuật ngữ",
            "5. Câu hỏi Gợi ý & Chủ đề Tự học",
            "6. Tài liệu Tham khảo"
        ]

        for i in range(1, 8):
            func_name = f"_render_tab{i}_help"
            func_node = next(
                (n for n in self.tree.body if isinstance(n, ast.FunctionDef) and n.name == func_name),
                None
            )
            self.assertIsNotNone(func_node, f"Function {func_name} must exist in help_pane.py")

            # Extract expanders
            expander_titles = []
            for node in ast.walk(func_node):
                if isinstance(node, ast.With):
                    for item in node.items:
                        call = item.context_expr
                        if isinstance(call, ast.Call) and getattr(call.func, "attr", None) == "expander":
                            if call.args and isinstance(call.args[0], ast.Constant):
                                expander_titles.append(call.args[0].value)

            self.assertEqual(
                len(expander_titles), 6,
                f"{func_name} must have exactly 6 expanders, found {len(expander_titles)}: {expander_titles}"
            )

            for idx, (title, prefix) in enumerate(zip(expander_titles, expected_prefixes)):
                self.assertTrue(
                    title.startswith(prefix),
                    f"{func_name} expander {idx+1} '{title}' must start with '{prefix}'"
                )


if __name__ == "__main__":
    unittest.main()
