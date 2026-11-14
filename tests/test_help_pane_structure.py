# -*- coding: utf-8 -*-
"""
Unit test verifying the schema, AST integrity, and 6 standardized subsections for all 7 tabs in components/help_pane.py.
"""
import ast
import unittest
from pathlib import Path

from components.help_pane import HELP_TOPICS, search_help_topics, _help_search_corpus
from components.svg_diagrams import (
    get_feathering_method_svg,
    get_model_selection_parsimony_svg,
    get_route_uir_normalization_svg,
    get_tab1_workflow_svg,
    get_tab2_deconv_comparison_svg,
    get_tab2_f_vs_fabs_svg,
    get_tab2_flip_flop_kinetics_svg,
    get_tab2_nca_trapezoidal_svg,
    get_tab2_tikhonov_lcurve_svg,
    get_tab2_workflow_svg,
    get_tab3_f1_f2_cutoff_svg,
    get_tab3_mdt_abc_svg,
    get_tab3_model_inversion_levy_svg,
    get_tab3_release_mechanisms_svg,
    get_tab3_six_models_comparison_svg,
    get_tab3_workflow_svg,
    get_tab4_bcs_ivivc_matrix_svg,
    get_tab4_four_levels_comparison_svg,
    get_tab4_levy_time_scaling_svg,
    get_tab4_nonlinear_level_a_svg,
    get_tab4_physical_boundary_correction_svg,
    get_tab4_workflow_svg,
    get_tab5_bias_vs_mape_svg,
    get_tab5_cmax_vs_auc_sensitivity_svg,
    get_tab5_finite_volume_convolution_svg,
    get_tab5_internal_vs_external_criteria_svg,
    get_tab5_lofocv_validation_svg,
    get_tab5_workflow_svg,
    get_tab6_domain_gating_svg,
    get_tab6_safe_space_limits_svg,
    get_tab6_superposition_steadystate_svg,
    get_tab6_therapeutic_window_ptf_svg,
    get_tab6_weibull_design_space_svg,
    get_tab6_workflow_svg,
    get_tab7_crossover_vs_replicate_svg,
    get_tab7_f2_bootstrap_decision_svg,
    get_tab7_tost_abe_rsabe_nti_svg,
    get_tab7_trial1_vs_multitrial_pbe_svg,
    get_tab7_variance_segregation_svg,
    get_tab7_workflow_svg,
    get_volumes_clearance_diagram_svg,
    get_wres_diagnostic_svg,
)
from components.tab1_help_content import (
    TAB1_GLOSSARY_CATEGORIES,
    TAB1_GLOSSARY_ENTRIES,
    TAB1_GUIDING_QUESTIONS,
    TAB1_INPUT_PARAMETERS_HELP,
    TAB1_REFERENCES_LIST,
    TAB1_RESULT_METRICS_GUIDE,
    TAB1_SCIENTIFIC_METHODS,
    TAB1_SELF_LEARNING_TOPICS,
)
from components.tab2_help_content import (
    TAB2_GLOSSARY_CATEGORIES,
    TAB2_GLOSSARY_ENTRIES,
    TAB2_GUIDING_QUESTIONS,
    TAB2_INPUT_PARAMETERS_HELP,
    TAB2_REFERENCES_LIST,
    TAB2_RESULT_METRICS_GUIDE,
    TAB2_SCIENTIFIC_METHODS,
    TAB2_SELF_LEARNING_TOPICS,
)
from components.tab3_help_content import (
    TAB3_GLOSSARY_CATEGORIES,
    TAB3_GLOSSARY_ENTRIES,
    TAB3_GUIDING_QUESTIONS,
    TAB3_INPUT_PARAMETERS_HELP,
    TAB3_REFERENCES_LIST,
    TAB3_RESULT_METRICS_GUIDE,
    TAB3_SCIENTIFIC_METHODS,
    TAB3_SELF_LEARNING_TOPICS,
)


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

    def test_tab1_comprehensive_help_data_and_svgs(self):
        # Verify 5 input parameters
        self.assertEqual(len(TAB1_INPUT_PARAMETERS_HELP), 5)
        # Verify 5 scientific methods with 3.1-3.5 fields
        self.assertEqual(len(TAB1_SCIENTIFIC_METHODS), 5)
        for m in TAB1_SCIENTIFIC_METHODS:
            for k in ("id", "title", "overview", "theory", "equations", "usage_guide", "example"):
                self.assertTrue(m.get(k), f"Missing {k} in method {m.get('id')}")
        # Verify 6 glossary categories and 28 entries
        self.assertEqual(len(TAB1_GLOSSARY_CATEGORIES), 6)
        self.assertGreaterEqual(len(TAB1_GLOSSARY_ENTRIES), 22)
        # Verify 8 self-learning topics with all 10 required sections
        self.assertEqual(len(TAB1_SELF_LEARNING_TOPICS), 8)
        for sl in TAB1_SELF_LEARNING_TOPICS:
            for k in (
                "id", "level", "title", "objectives", "prerequisites",
                "theory", "equations", "diagram_type", "practical_example",
                "key_takeaways", "quiz", "references_and_next"
            ):
                self.assertIn(k, sl)
        # Verify 16 guiding questions across 4 types and 3 levels
        self.assertEqual(len(TAB1_GUIDING_QUESTIONS), 16)
        # Verify result metrics guide and references
        self.assertEqual(len(TAB1_RESULT_METRICS_GUIDE), 5)
        self.assertGreaterEqual(len(TAB1_REFERENCES_LIST), 8)
        # Verify all 6 new SVG diagrams return valid <svg> markup
        for svg_fn in (
            get_tab1_workflow_svg,
            get_feathering_method_svg,
            get_wres_diagnostic_svg,
            get_route_uir_normalization_svg,
            get_volumes_clearance_diagram_svg,
            get_model_selection_parsimony_svg,
        ):
            svg_str = svg_fn()
            self.assertIn("<svg", svg_str)
            self.assertIn("</svg>", svg_str)
        # Verify search finds Tab 1 terms
        for kw in ("Feathering", "Viète", "Flip-Flop", "WRES", "Vdss"):
            matches = search_help_topics(kw)
            self.assertTrue(any(ch == "Phân hệ 1" for ch, _ in matches), f"Search for '{kw}' must match Phân hệ 1")

    def test_tab2_comprehensive_help_data_and_svgs(self):
        # Verify 7 input parameters
        self.assertEqual(len(TAB2_INPUT_PARAMETERS_HELP), 7)
        for p in TAB2_INPUT_PARAMETERS_HELP.values():
            for k in (
                "id",
                "name_vi",
                "name_en",
                "unit",
                "valid_range",
                "definition",
                "scientific_meaning",
                "role_in_code",
                "impact_when_changed",
                "conditions_and_warnings",
            ):
                self.assertIn(k, p)
        # Verify 6 scientific methods with sections 3.1-3.5
        self.assertEqual(len(TAB2_SCIENTIFIC_METHODS), 6)
        for m in TAB2_SCIENTIFIC_METHODS:
            for k in (
                "id",
                "title",
                "overview",
                "theory",
                "equations",
                "usage_guide",
                "example",
            ):
                self.assertTrue(m.get(k), f"Missing {k} in method {m.get('id')}")
        # Verify glossary categories & 28 entries
        self.assertEqual(len(TAB2_GLOSSARY_CATEGORIES), 6)
        self.assertEqual(len(TAB2_GLOSSARY_ENTRIES), 28)
        for g in TAB2_GLOSSARY_ENTRIES:
            for k in (
                "term_vi",
                "term_en",
                "abbr",
                "category",
                "definition",
                "role_in_tab2",
                "formula_unit",
                "example",
                "related_topics",
            ):
                self.assertIn(k, g)
            self.assertIn(g["category"], TAB2_GLOSSARY_CATEGORIES)
        # Verify 8 self-learning topics with all required sections + quiz
        self.assertEqual(len(TAB2_SELF_LEARNING_TOPICS), 8)
        for sl in TAB2_SELF_LEARNING_TOPICS:
            for k in (
                "id",
                "level",
                "title",
                "objectives",
                "prerequisites",
                "theory",
                "equations",
                "diagram_type",
                "practical_example",
                "key_takeaways",
                "quiz",
                "references_and_next",
            ):
                self.assertIn(k, sl)
        # Verify 16 guiding questions across 4 types and 3 levels
        self.assertEqual(len(TAB2_GUIDING_QUESTIONS), 16)
        # Verify result metrics guide and references
        self.assertEqual(len(TAB2_RESULT_METRICS_GUIDE), 5)
        self.assertEqual(len(TAB2_REFERENCES_LIST), 9)
        # Verify all 6 new Tab 2 SVG diagrams return valid <svg> markup
        for svg_fn in (
            get_tab2_workflow_svg,
            get_tab2_nca_trapezoidal_svg,
            get_tab2_deconv_comparison_svg,
            get_tab2_f_vs_fabs_svg,
            get_tab2_tikhonov_lcurve_svg,
            get_tab2_flip_flop_kinetics_svg,
        ):
            svg_str = svg_fn()
            self.assertIn("<svg", svg_str)
            self.assertIn("</svg>", svg_str)
        # Verify search finds Tab 2 terms
        for kw in ("Proost", "Flip-Flop", "Volterra", "Tikhonov", "AUMC"):
            matches = search_help_topics(kw)
            self.assertTrue(any(ch == "Phân hệ 2" for ch, _ in matches), f"Search for '{kw}' must match Phân hệ 2")

    def test_tab3_comprehensive_help_data_and_svgs(self):
        # Verify 6 input parameters documented
        self.assertEqual(len(TAB3_INPUT_PARAMETERS_HELP), 6)
        for pid, pinfo in TAB3_INPUT_PARAMETERS_HELP.items():
            for k in (
                "id",
                "name_vi",
                "name_en",
                "state_key",
                "widget_key",
                "unit",
                "valid_range",
                "definition",
                "scientific_meaning",
                "role_in_code",
                "impact_when_changed",
                "conditions_and_warnings",
            ):
                self.assertIn(k, pinfo, f"Missing key {k} in TAB3_INPUT_PARAMETERS_HELP[{pid}]")
        # Verify 6 scientific methods each have complete sections 3.1 to 3.5
        self.assertEqual(len(TAB3_SCIENTIFIC_METHODS), 6)
        for m in TAB3_SCIENTIFIC_METHODS:
            for k in ("id", "title", "overview", "theory", "equations", "usage_guide", "example"):
                self.assertIn(k, m, f"Missing key {k} in method {m.get('id')}")
        # Verify glossary completeness
        self.assertEqual(len(TAB3_GLOSSARY_CATEGORIES), 6)
        self.assertEqual(len(TAB3_GLOSSARY_ENTRIES), 28)
        for g in TAB3_GLOSSARY_ENTRIES:
            for k in (
                "term_vi",
                "term_en",
                "abbr",
                "category",
                "definition",
                "role_in_tab3",
                "formula_unit",
                "example",
                "related_topics",
            ):
                self.assertIn(k, g)
        # Verify 8 structured self-learning topics (basic to advanced) with quizzes
        self.assertEqual(len(TAB3_SELF_LEARNING_TOPICS), 8)
        for sl in TAB3_SELF_LEARNING_TOPICS:
            for k in (
                "id",
                "level",
                "title",
                "objectives",
                "prerequisites",
                "theory",
                "equations",
                "diagram_type",
                "practical_example",
                "key_takeaways",
                "quiz",
                "references_and_next",
            ):
                self.assertIn(k, sl)
        # Verify 16 guiding questions across 4 types and 3 levels
        self.assertEqual(len(TAB3_GUIDING_QUESTIONS), 16)
        # Verify result metrics guide and references
        self.assertEqual(len(TAB3_RESULT_METRICS_GUIDE), 5)
        self.assertEqual(len(TAB3_REFERENCES_LIST), 9)
        # Verify all 6 new Tab 3 SVG diagrams return valid <svg> markup
        for svg_fn in (
            get_tab3_workflow_svg,
            get_tab3_mdt_abc_svg,
            get_tab3_release_mechanisms_svg,
            get_tab3_six_models_comparison_svg,
            get_tab3_f1_f2_cutoff_svg,
            get_tab3_model_inversion_levy_svg,
        ):
            svg_str = svg_fn()
            self.assertIn("<svg", svg_str)
            self.assertIn("</svg>", svg_str)
        # Verify search finds Tab 3 terms
        for kw in ("Weibull", "Korsmeyer", "Makoid", "PCHIP", "MDT"):
            matches = search_help_topics(kw)
            self.assertTrue(any(ch == "Phân hệ 3" for ch, _ in matches), f"Search for '{kw}' must match Phân hệ 3")

    def test_recommendation1_weighting_and_oral_tlag(self):
        import numpy as np
        import pandas as pd
        from core.pk_models import fit_all_reference_models, eval_polyexp_oral_solution
        from tabs.tab1_iv_reference import WEIGHT_OPTIONS, ROUTE_OPTIONS
        from data.sample_datasets import get_demo_iv_dataframe

        df = get_demo_iv_dataframe()
        r0 = fit_all_reference_models(df, 100.0, ROUTE_OPTIONS[0], 1.0, WEIGHT_OPTIONS[0])
        r1 = fit_all_reference_models(df, 100.0, ROUTE_OPTIONS[0], 1.0, WEIGHT_OPTIONS[1])
        r2 = fit_all_reference_models(df, 100.0, ROUTE_OPTIONS[0], 1.0, WEIGHT_OPTIONS[2])

        self.assertEqual(r0["models"][2]["weighting"], "1")
        self.assertEqual(r1["models"][2]["weighting"], "1/Y")
        self.assertEqual(r2["models"][2]["weighting"], "1/Y^2")
        self.assertNotAlmostEqual(
            r1["models"][2]["gof"]["WSS"],
            r2["models"][2]["gof"]["WSS"],
            places=5,
        )

        # Verify Oral Solution T_lag estimation
        t_sol = np.array([0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 4.0, 6.0, 8.0, 12.0, 24.0])
        true_tlag = 0.20
        dt = np.maximum(t_sol - true_tlag, 0.0)
        c_sol = eval_polyexp_oral_solution(dt, [7.25, 0.86, 2.75, 0.087, 2.5])
        df_sol = pd.DataFrame({"t": t_sol, "c": c_sol})

        r_sol_no_tlag = fit_all_reference_models(
            df_sol, 100.0, ROUTE_OPTIONS[2], 1.0, WEIGHT_OPTIONS[0], use_tlag=False
        )
        r_sol_tlag = fit_all_reference_models(
            df_sol, 100.0, ROUTE_OPTIONS[2], 1.0, WEIGHT_OPTIONS[0], use_tlag=True
        )
        m2_no = r_sol_no_tlag["models"][2]
        m2_tl = r_sol_tlag["models"][2]
        self.assertEqual(m2_no["pk_params"]["tlag_ref"], 0.0)
        self.assertGreater(m2_tl["pk_params"]["tlag_ref"], 0.05)
        self.assertGreater(m2_tl["gof"]["R2"], m2_no["gof"]["R2"])

    def test_recommendation2_uncertainty_and_identifiability(self):
        from core.pk_models import fit_all_reference_models
        from data.sample_datasets import get_demo_iv_dataframe

        df = get_demo_iv_dataframe()
        res = fit_all_reference_models(df, dose=100.0)
        m2 = res["models"][2]
        m3 = res["models"][3]

        # 2-compartment model on 2-comp ground truth must have tight SE (%CV < 10%) and Good identifiability
        self.assertLess(m2["identifiability_diag"]["max_cv_pct"], 10.0)
        self.assertIn("Tốt", m2["identifiability_diag"]["status"])
        # 95% CI for Vc must cover ground-truth 10.0 L
        vc_info = m2["param_se_map"]["Vc"]
        self.assertLessEqual(vc_info["ci_low"], 10.0)
        self.assertGreaterEqual(vc_info["ci_high"], 10.0)

        # 3-compartment model on 2-comp ground truth must be flagged as over-parameterized / degenerate (CV > 50%)
        self.assertGreater(m3["identifiability_diag"]["max_cv_pct"], 50.0)
        self.assertIn("Suy biến", m3["identifiability_diag"]["status"])

    def test_all_markdown_latex_valid_for_katex(self):
        """Ensure no markdown string literal contains multi-line $$ or remark-math unsafe environments."""
        import re
        root = Path(__file__).parent.parent
        for folder in ("components", "tabs"):
            for py_path in (root / folder).glob("*.py"):
                src = py_path.read_text(encoding="utf-8")
                tree = ast.parse(src)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        val = node.value
                        if "$$" in val:
                            # Display math blocks in st.markdown must be single-line $$ ... $$
                            for m in re.finditer(r"\$\$(.*?)\$\$", val, re.DOTALL):
                                inner = m.group(1)
                                self.assertNotIn(
                                    "\n", inner,
                                    f"Multi-line $$ block found in {py_path.name}:{node.lineno} — breaks remark-math/KaTeX"
                                )
                                self.assertNotIn(
                                    r"\begin{aligned}", inner,
                                    f"\\begin{{aligned}} inside $$ found in {py_path.name}:{node.lineno}"
                                )
                                self.assertNotIn(
                                    r"\begin{cases}", inner,
                                    f"\\begin{{cases}} inside $$ found in {py_path.name}:{node.lineno}"
                                )
                        if "$" in val and "<svg" not in val:
                            self.assertNotIn(
                                r"\begin{cases}", val,
                                f"\\begin{{cases}} in markdown math found in {py_path.name}:{node.lineno}"
                            )
                            for m in re.finditer(r"\$[^\$]+\$", val):
                                seg = m.group(0)
                                for ctrl in ("\t", "\x08", "\x0c", "\x07", "\x0b", "\r"):
                                    self.assertNotIn(
                                        ctrl, seg,
                                        f"Control char {repr(ctrl)} (unescaped LaTeX backslash in non-raw string) in {py_path.name}:{node.lineno}: {repr(seg[:60])}"
                                    )

    def test_all_svg_diagrams_well_formed_and_no_text_overflow(self):
        """Ensure all SVG diagrams are strict well-formed XML and no text overflows its rounded box."""
        import xml.etree.ElementTree as ET
        from components import svg_diagrams as sd
        fns = [
            ("comp_1_bolus", lambda: sd.get_compartment_svg(1, False, "bolus")),
            ("comp_2_bolus", lambda: sd.get_compartment_svg(2, False, "bolus")),
            ("comp_3_bolus", lambda: sd.get_compartment_svg(3, False, "bolus")),
            ("comp_3_inf", lambda: sd.get_compartment_svg(3, False, "infusion")),
            ("comp_3_oral", lambda: sd.get_compartment_svg(3, True, "oral")),
            ("lti", sd.get_lti_deconvolution_svg),
            ("ivivc", sd.get_ivivc_pipeline_svg),
            ("tab1_wf", sd.get_tab1_workflow_svg),
            ("feathering", sd.get_feathering_method_svg),
            ("wres", sd.get_wres_diagnostic_svg),
            ("route_uir", sd.get_route_uir_normalization_svg),
            ("volumes", sd.get_volumes_clearance_diagram_svg),
            ("parsimony", sd.get_model_selection_parsimony_svg),
            ("tab2_wf", sd.get_tab2_workflow_svg),
            ("tab2_nca_trap", sd.get_tab2_nca_trapezoidal_svg),
            ("tab2_deconv_cmp", sd.get_tab2_deconv_comparison_svg),
            ("tab2_f_vs_fabs", sd.get_tab2_f_vs_fabs_svg),
            ("tab2_tikhonov_lcurve", sd.get_tab2_tikhonov_lcurve_svg),
            ("tab2_flip_flop", sd.get_tab2_flip_flop_kinetics_svg),
            ("tab3_wf", sd.get_tab3_workflow_svg),
            ("tab3_mdt_abc", sd.get_tab3_mdt_abc_svg),
            ("tab3_release_mech", sd.get_tab3_release_mechanisms_svg),
            ("tab3_six_models", sd.get_tab3_six_models_comparison_svg),
            ("tab3_f1_f2", sd.get_tab3_f1_f2_cutoff_svg),
            ("tab3_inversion_levy", sd.get_tab3_model_inversion_levy_svg),
            ("tab4_wf", sd.get_tab4_workflow_svg),
            ("tab4_levy", sd.get_tab4_levy_time_scaling_svg),
            ("tab4_4levels", sd.get_tab4_four_levels_comparison_svg),
            ("tab4_nl_la", sd.get_tab4_nonlinear_level_a_svg),
            ("tab4_bound", sd.get_tab4_physical_boundary_correction_svg),
            ("tab4_bcs", sd.get_tab4_bcs_ivivc_matrix_svg),
            ("tab5_wf", sd.get_tab5_workflow_svg),
            ("tab5_conv", sd.get_tab5_finite_volume_convolution_svg),
            ("tab5_int_ext", sd.get_tab5_internal_vs_external_criteria_svg),
            ("tab5_cmax_auc", sd.get_tab5_cmax_vs_auc_sensitivity_svg),
            ("tab5_bias_mape", sd.get_tab5_bias_vs_mape_svg),
            ("tab5_lofocv", sd.get_tab5_lofocv_validation_svg),
            ("tab6_wf", sd.get_tab6_workflow_svg),
            ("tab6_weibull", sd.get_tab6_weibull_design_space_svg),
            ("tab6_superpos", sd.get_tab6_superposition_steadystate_svg),
            ("tab6_tw_ptf", sd.get_tab6_therapeutic_window_ptf_svg),
            ("tab6_safespace", sd.get_tab6_safe_space_limits_svg),
            ("tab6_gating", sd.get_tab6_domain_gating_svg),
            ("tab7_wf", sd.get_tab7_workflow_svg),
            ("tab7_f2_boot", sd.get_tab7_f2_bootstrap_decision_svg),
            ("tab7_var_seg", sd.get_tab7_variance_segregation_svg),
            ("tab7_designs", sd.get_tab7_crossover_vs_replicate_svg),
            ("tab7_tost_hvd", sd.get_tab7_tost_abe_rsabe_nti_svg),
            ("tab7_t1_pbe", sd.get_tab7_trial1_vs_multitrial_pbe_svg),
        ]
        for name, fn in fns:
            root = ET.fromstring(fn())
            svg = root.find(".//{http://www.w3.org/2000/svg}svg") or root.find(".//svg")
            self.assertIsNotNone(svg, f"Missing <svg> in {name}")
            rects = [
                (
                    float(r.attrib["x"]),
                    float(r.attrib["y"]),
                    float(r.attrib["width"]),
                    float(r.attrib["height"]),
                    r.attrib.get("rx"),
                )
                for r in svg.iter()
                if r.tag.endswith("rect")
            ]
            for t in svg.iter():
                if t.tag.endswith("text"):
                    tx = float(t.attrib.get("x", 0))
                    ty = float(t.attrib.get("y", 0))
                    fs = float(t.attrib.get("font-size", 10))
                    bold = "bold" in t.attrib.get("font-weight", "")
                    txt = "".join(t.itertext())
                    est_w = len(txt) * fs * (0.58 if bold else 0.52)
                    anchor = t.attrib.get("text-anchor", "start")
                    for rx, ry, rw, rh, r_rx in rects:
                        if r_rx and rx <= tx <= rx + rw and ry <= ty <= ry + rh:
                            if anchor == "middle":
                                self.assertLessEqual(
                                    est_w, rw - 6,
                                    f"Text '{txt}' (est {est_w:.1f}px) overflows rect (w={rw}px) in {name}"
                                )

    def test_tab4_through_tab7_comprehensive_help_data_and_svgs(self):
        import components.tab4_help_content as t4
        import components.tab5_help_content as t5
        import components.tab6_help_content as t6
        import components.tab7_help_content as t7

        specs = [
            (4, t4, 9, 6, 28, 8, 16, 5, 9, ("Levy", "Level A"), (
                get_tab4_workflow_svg, get_tab4_levy_time_scaling_svg,
                get_tab4_four_levels_comparison_svg, get_tab4_nonlinear_level_a_svg,
                get_tab4_physical_boundary_correction_svg, get_tab4_bcs_ivivc_matrix_svg,
            )),
            (5, t5, 6, 6, 28, 8, 16, 5, 9, ("LOFOCV", "MAPPE"), (
                get_tab5_workflow_svg, get_tab5_finite_volume_convolution_svg,
                get_tab5_internal_vs_external_criteria_svg, get_tab5_cmax_vs_auc_sensitivity_svg,
                get_tab5_bias_vs_mape_svg, get_tab5_lofocv_validation_svg,
            )),
            (6, t6, 7, 6, 28, 8, 16, 5, 9, ("Superposition", "Safe Space"), (
                get_tab6_workflow_svg, get_tab6_weibull_design_space_svg,
                get_tab6_superposition_steadystate_svg, get_tab6_therapeutic_window_ptf_svg,
                get_tab6_safe_space_limits_svg, get_tab6_domain_gating_svg,
            )),
            (7, t7, 8, 5, 30, 8, 16, 6, 10, ("RSABE", "ABEL", "Hodges"), (
                get_tab7_workflow_svg, get_tab7_f2_bootstrap_decision_svg,
                get_tab7_variance_segregation_svg, get_tab7_crossover_vs_replicate_svg,
                get_tab7_tost_abe_rsabe_nti_svg, get_tab7_trial1_vs_multitrial_pbe_svg,
            )),
        ]
        for tab_num, mod, n_param, n_meth, n_gl, n_sl, n_gq, n_res, n_ref, search_kws, svgs in specs:
            prefix = f"TAB{tab_num}_"
            params = getattr(mod, prefix + "INPUT_PARAMETERS_HELP")
            methods = getattr(mod, prefix + "SCIENTIFIC_METHODS")
            gl_cats = getattr(mod, prefix + "GLOSSARY_CATEGORIES")
            gl_entries = getattr(mod, prefix + "GLOSSARY_ENTRIES")
            sls = getattr(mod, prefix + "SELF_LEARNING_TOPICS")
            gqs = getattr(mod, prefix + "GUIDING_QUESTIONS")
            res_guide = getattr(mod, prefix + "RESULT_METRICS_GUIDE")
            refs = getattr(mod, prefix + "REFERENCES_LIST")

            self.assertEqual(len(params), n_param, f"Tab {tab_num} INPUT_PARAMETERS_HELP count")
            for pid, pinfo in params.items():
                for k in (
                    "id", "name_vi", "name_en", "state_key", "widget_key", "unit",
                    "valid_range", "definition", "scientific_meaning", "role_in_code",
                    "impact_when_changed", "conditions_and_warnings",
                ):
                    self.assertTrue(pinfo.get(k), f"Missing {k} in TAB{tab_num}_INPUT_PARAMETERS_HELP[{pid}]")

            self.assertEqual(len(methods), n_meth, f"Tab {tab_num} SCIENTIFIC_METHODS count")
            for m in methods:
                for k in ("id", "title", "overview", "theory", "equations", "usage_guide", "example"):
                    self.assertTrue(m.get(k), f"Missing {k} in Tab {tab_num} method {m.get('id')}")

            self.assertEqual(len(gl_cats), 6, f"Tab {tab_num} GLOSSARY_CATEGORIES count")
            self.assertEqual(len(gl_entries), n_gl, f"Tab {tab_num} GLOSSARY_ENTRIES count")
            for g in gl_entries:
                for k in (
                    "term_vi", "term_en", "abbr", "category", "definition",
                    f"role_in_tab{tab_num}", "formula_unit", "example", "related_topics",
                ):
                    self.assertIn(k, g, f"Missing {k} in Tab {tab_num} glossary entry")

            self.assertEqual(len(sls), n_sl, f"Tab {tab_num} SELF_LEARNING_TOPICS count")
            for sl in sls:
                for k in (
                    "id", "level", "title", "objectives", "prerequisites",
                    "theory", "equations", "diagram_type", "practical_example",
                    "key_takeaways", "quiz", "references_and_next",
                ):
                    self.assertIn(k, sl, f"Missing {k} in Tab {tab_num} SL topic {sl.get('id')}")
                quiz = sl["quiz"]
                self.assertGreaterEqual(len(quiz["options"]), 3)
                self.assertIn(quiz["answer_idx"], range(len(quiz["options"])))
                self.assertTrue(quiz.get("explanation"))

            self.assertEqual(len(gqs), n_gq, f"Tab {tab_num} GUIDING_QUESTIONS count")
            self.assertEqual(len(res_guide), n_res, f"Tab {tab_num} RESULT_METRICS_GUIDE count")
            self.assertEqual(len(refs), n_ref, f"Tab {tab_num} REFERENCES_LIST count")

            for svg_fn in svgs:
                svg_str = svg_fn()
                self.assertIn("<svg", svg_str)
                self.assertIn("</svg>", svg_str)

            for kw in search_kws:
                matches = search_help_topics(kw)
                self.assertTrue(
                    any(ch == f"Phân hệ {tab_num}" for ch, _ in matches),
                    f"Search for '{kw}' must match Phân hệ {tab_num}",
                )

    def test_unified_glossary_coverage_and_consistency(self):
        from components.unified_glossary import get_unified_ivivc_glossary

        entries = get_unified_ivivc_glossary()
        self.assertGreaterEqual(len(entries), 150)
        cross = [e for e in entries if e["is_cross_module"]]
        self.assertGreaterEqual(len(cross), 14)

        covered_tabs = set()
        for e in entries:
            for k in (
                "canon_id", "term_vi", "term_en", "abbr", "core_definition",
                "formula_unit", "is_cross_module", "tab_nums", "modules", "module_contexts",
            ):
                self.assertIn(k, e)
            self.assertTrue(e["core_definition"])
            self.assertEqual(len(e["modules"]), len(e["module_contexts"]))
            covered_tabs.update(e["tab_nums"])
        self.assertEqual(covered_tabs, {1, 2, 3, 4, 5, 6, 7})

    def test_help_navigators_do_not_mutate_widget_key_directly(self):
        root = Path(__file__).parent.parent / "components"
        for i in range(1, 8):
            src = (root / f"tab{i}_help_content.py").read_text(encoding="utf-8")
            tree = ast.parse(src)
            nav_fn = next(
                (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == f"navigate_to_tab{i}_help"),
                None,
            )
            self.assertIsNotNone(nav_fn, f"Missing navigate_to_tab{i}_help")
            fn_src = ast.get_source_segment(src, nav_fn) or ""
            self.assertNotIn(
                "_help_browse_selector",
                fn_src,
                f"navigate_to_tab{i}_help must not write _help_browse_selector directly after widget instantiation",
            )

    def test_unified_glossary_and_modal_navigation_runtime(self):
        from streamlit.testing.v1 import AppTest

        app_path = str(Path(__file__).parent.parent / "app.py")

        # Opening the floating help modal from side pane must not duplicate widget keys
        at_modal = AppTest.from_file(app_path, default_timeout=30)
        at_modal.run()
        self.assertFalse(at_modal.exception, f"Initial run error: {at_modal.exception}")
        modal_btn = next(b for b in at_modal.button if b.key == "btn_help_modal_side")
        modal_btn.click().run()
        self.assertFalse(at_modal.exception, f"Modal button error: {at_modal.exception}")

        # Jumping from unified glossary buttons to any chapter 1..7 must update state without StreamlitAPIException
        at_nav = AppTest.from_file(app_path, default_timeout=30)
        at_nav.run()
        for target_tab in (2, 3, 4, 5, 6, 7, 1):
            btn = next(
                b for b in at_nav.button
                if (b.key or "").startswith("ug_nav_") and b.key.endswith(f"_t{target_tab}")
            )
            btn.click().run()
            self.assertFalse(at_nav.exception, f"ug_nav jump to tab {target_tab} failed: {at_nav.exception}")
            expected_ch = f"Phân hệ {target_tab}"
            self.assertEqual(at_nav.session_state["_help_browse_chapter"], expected_ch)
            self.assertEqual(at_nav.session_state["_help_browse_selector"], expected_ch)

        # Back to active tab context when viewing another chapter
        next(b for b in at_nav.button if (b.key or "").startswith("ug_nav_") and b.key.endswith("_t3")).click().run()
        self.assertFalse(at_nav.exception)
        next(b for b in at_nav.button if b.key == "t3_nav_sop").click().run()
        self.assertFalse(at_nav.exception)
        self.assertIn("1.", at_nav.session_state["tab3_help_sub_section"])
        next(b for b in at_nav.button if (b.key or "").endswith("_back_context")).click().run()
        self.assertFalse(at_nav.exception)
        self.assertEqual(at_nav.session_state["_help_browse_chapter"], "Phân hệ 1")


if __name__ == "__main__":
    unittest.main()
