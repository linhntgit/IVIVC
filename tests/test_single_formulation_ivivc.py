# -*- coding: utf-8 -*-
"""
Kiểm thử toàn diện luồng xây dựng IVIVC Mức A từ 1 công thức bào chế (Chế độ Thăm dò / Exploratory)
và các rào chắn không tạo hồi quy giả cho Mức B, C, D.
"""

import sys
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
import streamlit as st
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from components.report_exporter import (
    generate_excel_report_bytes,
    generate_html_report,
    generate_word_report_bytes,
)
from core.deconvolution import run_all_deconvolutions_for_formulation
from core.dissolution import fit_all_dissolution_models
from core.ivivc import (
    LEVEL_A_MODEL_NAMES,
    build_level_b_correlation,
    build_level_c_correlations,
    build_level_d_correlation,
    build_levy_plot_and_level_a,
)
from core.metrics import compute_nca_parameters
from core.pk_models import fit_all_reference_models
from core.state_manager import CALCULATED_STAGE_KEYS, EXPORTABLE_KEYS, TAB_NAMES
from core.vbe_engine import check_ivivc_applicability
from data.sample_datasets import (
    get_demo_dissolution_dict,
    get_demo_iv_dataframe,
    get_demo_oral_dict,
)


def _snapshot_session_state(session_state_obj) -> dict:
    """Sao chép dữ liệu báo cáo qua giao diện công khai của AppTest."""
    keys = [*EXPORTABLE_KEYS, *CALCULATED_STAGE_KEYS, "_calculation_versions", "_report_views"]
    return {key: session_state_obj[key] for key in keys if key in session_state_obj}


class TestSingleFormulationCoreLogic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df_iv = get_demo_iv_dataframe("IV Bolus")
        cls.iv_fit = fit_all_reference_models(
            df_iv=cls.df_iv,
            dose=100.0,
            route="Tiêm tĩnh mạch nhanh (IV Bolus)",
            weighting="Đồng nhất (w = 1)",
        )
        cls.locked_uir = cls.iv_fit["models"][cls.iv_fit["best_n_comp"]]
        cls.pk_iv = cls.locked_uir["pk_params"]

        cls.form_name = "Công thức B (Trung bình)"
        cls.df_oral = get_demo_oral_dict()[cls.form_name]
        cls.df_diss = get_demo_dissolution_dict()[cls.form_name]

        t_o = cls.df_oral.iloc[:, 0].to_numpy(dtype=float)
        c_o = cls.df_oral.iloc[:, 1].to_numpy(dtype=float)
        cls.nca_res = compute_nca_parameters(
            t=t_o,
            c=c_o,
            dose=100.0,
            auc_inf_iv=float(cls.pk_iv["AUC_0_inf"]),
            dose_iv=100.0,
        )
        cls.deconv_all = run_all_deconvolutions_for_formulation(
            df_oral=pd.DataFrame({"t": cls.nca_res["t_calc"], "c": cls.nca_res["c_calc"]}),
            dose_oral=100.0,
            locked_uir_model=cls.locked_uir,
            nca_res=cls.nca_res,
        )
        cls.diss_fit = fit_all_dissolution_models(cls.df_diss)
        cls.diss_model = cls.diss_fit["models"][cls.diss_fit["best_model_name"]]

    def test_level_a_works_with_single_formulation(self):
        deconv_method = "Loo-Riegelman (2 ngăn - Proost 1985)"
        res_a = build_levy_plot_and_level_a(
            selected_formulations=[self.form_name],
            deconv_by_form={self.form_name: cls_dec}
            if (cls_dec := self.deconv_all[deconv_method])
            else {},
            diss_models_by_form={self.form_name: self.diss_model},
            use_levy_scaling=True,
        )
        self.assertTrue(res_a["is_single_formulation"])
        self.assertEqual(res_a["n_formulations"], 1)
        self.assertGreaterEqual(len(res_a["levy_df"]), 2)
        self.assertGreaterEqual(len(res_a["level_a_df"]), 4)
        for m_name in LEVEL_A_MODEL_NAMES:
            self.assertIn(m_name, res_a["level_a_models"])
            self.assertTrue(np.isfinite(res_a["level_a_models"][m_name]["R2"]))

    def test_levels_b_c_d_mark_unavailable_without_fake_regression(self):
        forms = [self.form_name]
        diss_stage_by_form = {self.form_name: self.diss_fit}
        diss_models_by_form = {self.form_name: self.diss_model}
        oral_nca_by_form = {self.form_name: self.nca_res}
        mrt_iv = float(self.pk_iv.get("MRT", self.pk_iv.get("MRT_iv", 6.0)))

        res_b = build_level_b_correlation(
            selected_formulations=forms,
            diss_stage_by_form=diss_stage_by_form,
            oral_nca_by_form=oral_nca_by_form,
            mrt_iv=mrt_iv,
        )
        self.assertFalse(res_b["available"])
        self.assertTrue(res_b["unavailable_reason"])
        self.assertEqual(len(res_b["df_level_b"]), 1)
        self.assertNotEqual(res_b["reg_mrt"]["R2"], 1.0)
        self.assertEqual(res_b["reg_mrt"]["R2"], 0.0)

        res_c = build_level_c_correlations(
            selected_formulations=forms,
            diss_models_by_form=diss_models_by_form,
            oral_nca_by_form=oral_nca_by_form,
        )
        self.assertFalse(res_c["available"])
        self.assertTrue(res_c["unavailable_reason"])
        self.assertEqual(len(res_c["df_single"]), 1)

        res_d = build_level_d_correlation(
            selected_formulations=forms,
            diss_stage_by_form=diss_stage_by_form,
            diss_models_by_form=diss_models_by_form,
            oral_nca_by_form=oral_nca_by_form,
        )
        self.assertFalse(res_d["available"])
        self.assertTrue(res_d["unavailable_reason"])
        self.assertEqual(len(res_d["df_level_d"]), 1)
        self.assertTrue(np.isnan(res_d["spearman_rho"]))
        self.assertTrue(np.isnan(res_d["kendall_tau"]))

    def test_vbe_applicability_allows_but_flags_single_formulation(self):
        locked_ivivc_1f = {
            "is_single_formulation": True,
            "n_calibration_formulations": 1,
            "use_levy_scaling": True,
            "level_a_slope": 1.0,
            "level_a_intercept": 0.0,
            "mean_F_bioavail": 0.85,
        }
        chk = check_ivivc_applicability(
            locked_ivivc=locked_ivivc_1f,
            locked_uir_model=self.locked_uir,
            val_internal={"overall_pass": True},
            val_external={"status_code": "PASS"},
            r_model_info={"params": {"Dmax": 95.0}},
            t_model_info={"params": {"Dmax": 95.0}},
            washout_days=7.0,
        )
        self.assertTrue(chk["is_applicable"])
        self.assertTrue(chk["is_single_formulation"])
        self.assertEqual(chk["validation_status"], "EXPLORATORY_1F_EXTERNAL_VALIDATED")
        self.assertTrue(any("1 công thức" in w for w in chk["warnings"]))


class TestSingleFormulationAppEndToEnd(unittest.TestCase):
    def test_delete_down_to_one_formulation_and_run_tabs_2_to_7_and_reports(self):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
        self.assertFalse(at.exception)

        # Giảm n_trials cho Tab 7 chạy nhanh
        at.session_state["vbe_n_trials"] = 2

        # Vào Phân hệ 2 và xóa từ 3 -> 2 -> 1 công thức
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[1]).run()
        self.assertFalse(at.exception)
        self.assertFalse(at.button(key="btn_del_form_tab2").disabled)

        at.button(key="btn_del_form_tab2").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["df_oral_dict"]), 2)
        self.assertFalse(at.button(key="btn_del_form_tab2").disabled)

        at.button(key="btn_del_form_tab2").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["df_oral_dict"]), 1)
        self.assertEqual(len(at.session_state["df_diss_dict"]), 1)
        self.assertTrue(at.button(key="btn_del_form_tab2").disabled)

        remaining_form = next(iter(at.session_state["df_oral_dict"].keys()))

        # Phân hệ 3
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[2]).run()
        self.assertFalse(at.exception)
        self.assertIsNotNone(at.session_state["calibration_dissolution_stage"])
        self.assertEqual(list(at.session_state["locked_diss_models"].keys()), [remaining_form])
        self.assertTrue(any("tối thiểu 2 công thức" in i.value for i in at.info))

        # Phân hệ 4
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[3]).run()
        self.assertFalse(at.exception)
        locked_ivivc = at.session_state["locked_ivivc_model"]
        ivivc_stage = at.session_state["ivivc_stage"]
        self.assertIsNotNone(locked_ivivc)
        self.assertTrue(locked_ivivc["is_single_formulation"])
        self.assertEqual(locked_ivivc["n_calibration_formulations"], 1)
        self.assertEqual(locked_ivivc["calibration_forms"], [remaining_form])
        self.assertFalse(ivivc_stage["level_b"]["available"])
        self.assertFalse(ivivc_stage["level_c"]["available"])
        self.assertFalse(ivivc_stage["level_d"]["available"])
        self.assertTrue(any("1 Công thức Đơn lẻ" in w.value for w in at.warning))

        # Phân hệ 5
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[4]).run()
        self.assertFalse(at.exception)
        val_int = at.session_state["validation_internal_stage"]
        val_ext = at.session_state["validation_external_stage"]
        self.assertIsNotNone(val_int)
        self.assertTrue(val_int["complete"])
        self.assertIsNotNone(val_ext)
        self.assertTrue(any("1 Công thức (Chế độ Thăm dò)" in w.value for w in at.warning))

        # Phân hệ 6
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[5]).run()
        self.assertFalse(at.exception)
        ss_stage = at.session_state["tab6_safe_space_stage"]
        self.assertIsNotNone(ss_stage)
        self.assertFalse(ss_stage["evaluable"])
        self.assertFalse(ss_stage["fda_pass"])
        self.assertTrue(any("1 Công thức" in w.value for w in at.warning))

        # Phân hệ 7
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[6]).run()
        self.assertFalse(at.exception)
        vbe_stage = at.session_state["vbe_stage"]
        self.assertIsNotNone(vbe_stage)
        self.assertTrue(vbe_stage["is_ready"])
        self.assertFalse(vbe_stage["regulatory_ready"])
        self.assertTrue(vbe_stage["step5_applicability"]["is_single_formulation"])
        self.assertTrue(any("VBE Thăm dò (IVIVC 1 Công thức)" in w.value for w in at.warning))

        # Xuất báo cáo HTML, Excel, Word trên phiên 1 công thức
        snap = _snapshot_session_state(at.session_state)
        with patch.object(st, "session_state", snap):
            html_out = generate_html_report()
            xlsx_bytes = generate_excel_report_bytes()
            docx_bytes = generate_word_report_bytes()
        self.assertIn("1 công thức", html_out)
        self.assertGreater(len(xlsx_bytes), 1000)
        self.assertGreater(len(docx_bytes), 1000)

    def test_fill_only_one_formulation_leaving_second_empty(self):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
        self.assertFalse(at.exception)

        # Mô phỏng sau "Xoá tất cả dữ liệu": giữ 2 bảng nhưng chỉ nhập dữ liệu cho Công thức A, để trống Công thức B
        demo_oral = get_demo_oral_dict()["Công thức B (Trung bình)"].copy()
        demo_diss = get_demo_dissolution_dict()["Công thức B (Trung bình)"].copy()
        empty_oral = pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "Nồng độ (mg/L)": pd.Series(dtype=float)})
        empty_diss = pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "% Hòa tan": pd.Series(dtype=float)})

        at.session_state["df_oral_dict"] = {"Công thức A": demo_oral, "Công thức B": empty_oral}
        at.session_state["oral_doses_dict"] = {"Công thức A": 100.0, "Công thức B": 100.0}
        at.session_state["df_diss_dict"] = {"Công thức A": demo_diss, "Công thức B": empty_diss}
        at.session_state["ivivc_selected_formulations"] = ["Công thức A", "Công thức B"]
        for sk in (
            "oral_nca_stage",
            "deconv_stage",
            "calibration_dissolution_stage",
            "ivivc_stage",
            "locked_ivivc_model",
            "validation_internal_stage",
            "validation_external_stage",
        ):
            at.session_state[sk] = None
        at.session_state["locked_diss_models"] = {}
        at.session_state["_calculation_versions"] = {}

        # Tab 2
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[1]).run()
        self.assertFalse(at.exception)
        self.assertEqual(list(at.session_state["deconv_stage"].keys()), ["Công thức A"])

        # Tab 3: khớp Công thức A, bỏ qua Công thức B trống
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[2]).run()
        self.assertFalse(at.exception)
        self.assertIsNotNone(at.session_state["calibration_dissolution_stage"])
        self.assertEqual(list(at.session_state["locked_diss_models"].keys()), ["Công thức A"])
        self.assertTrue(any("Công thức B" in i.value for i in at.info))

        # Tab 4: dựng được Level A cho Công thức A
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[3]).run()
        self.assertFalse(at.exception)
        locked_ivivc = at.session_state["locked_ivivc_model"]
        self.assertIsNotNone(locked_ivivc)
        self.assertTrue(locked_ivivc["is_single_formulation"])
        self.assertEqual(locked_ivivc["calibration_forms"], ["Công thức A"])
        self.assertEqual(locked_ivivc["selected_formulations"], ["Công thức A"])

        # Tab 5: không báo lỗi excluded giả cho Công thức B trống
        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[4]).run()
        self.assertFalse(at.exception)
        val_int = at.session_state["validation_internal_stage"]
        self.assertTrue(val_int["complete"])
        self.assertEqual(val_int["excluded"], {})

    def test_select_single_formulation_in_tab4_multiselect(self):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
        self.assertFalse(at.exception)

        at.radio(key="persist_active_tab_radio").set_value(TAB_NAMES[3]).run()
        self.assertFalse(at.exception)

        target_form = "Công thức B (Trung bình)"
        at.multiselect(key="ui_tab4_sel_forms").set_value([target_form]).run()
        at.button(key="btn_run_tab4").click().run()
        self.assertFalse(at.exception)

        locked_ivivc = at.session_state["locked_ivivc_model"]
        self.assertTrue(locked_ivivc["is_single_formulation"])
        self.assertEqual(locked_ivivc["calibration_forms"], [target_form])
        self.assertEqual(locked_ivivc["n_calibration_formulations"], 1)


if __name__ == "__main__":
    unittest.main()
