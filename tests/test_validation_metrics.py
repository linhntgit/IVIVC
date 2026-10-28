# -*- coding: utf-8 -*-
"""
Bộ kiểm thử tự động cho Thẩm định Nội và Ngoại Mô hình IVIVC (Tab 5):
Xác minh phép tính Sai số dự đoán tuyệt đối trung bình chung (Overall Mean %PE),
Sai số dự đoán có dấu (Signed %PE / Bias / %MPE), và dòng tổng kết FDA trong summary_df.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import numpy as np
import pandas as pd

from core.convolution import run_internal_validation, run_external_validation
from core.metrics import compute_percent_pe
from data.sample_datasets import (
    get_demo_dissolution_dict,
    get_demo_oral_dict,
    get_demo_external_validation_data,
)


def test_percent_pe_and_signed_pe_math():
    """Kiểm tra công thức %PE tuyệt đối và có dấu."""
    obs = 10.0
    pred_high = 11.0  # Over-prediction 10%
    pred_low = 9.0   # Under-prediction 10%

    pe_high = compute_percent_pe(obs, pred_high)
    pe_low = compute_percent_pe(obs, pred_low)
    assert abs(pe_high - 10.0) < 1e-6
    assert abs(pe_low - 10.0) < 1e-6

    signed_high = (pred_high - obs) / obs * 100.0
    signed_low = (pred_low - obs) / obs * 100.0
    assert abs(signed_high - (+10.0)) < 1e-6
    assert abs(signed_low - (-10.0)) < 1e-6


def test_internal_validation_overall_mean_pe_and_summary_row():
    """Kiểm tra Thẩm định Nội: tính Overall Mean %PE, Bias, và dòng tổng kết."""
    df_diss = get_demo_dissolution_dict()
    df_oral = get_demo_oral_dict()

    form_names = ["Công thức A (Chậm)", "Công thức B (Trung bình)", "Công thức C (Nhanh)"]
    # Dữ liệu mô phỏng IVIVC & UIR đã khóa
    locked_ivivc = {
        "selected_level_a_model": "Tuyến tính (Linear)",
        "level_a_slope": 0.98,
        "level_a_intercept": 1.2,
        "mean_F_bioavail": 0.85,
        "use_levy_scaling": True,
        "levy_a": 0.20,
        "levy_b": 1.35,
        "selected_formulations": form_names,
    }
    locked_uir = {
        "model_name": "Mô hình 2 ngăn",
        "route": "Tiêm tĩnh mạch Bolus (IV Bolus)",
        "dose": 100.0,
        "macro_pairs": [(3.8, 0.80), (1.6, 0.15)],
        "pk_params": {
            "Vc": 10.0,
            "CL": 2.5,
            "k10": 0.25,
            "k12": 0.40,
            "k21": 0.30,
            "alpha": 0.80,
            "beta": 0.15,
            "A": 3.8,
            "B": 1.6,
        },
    }
    diss_models = {
        "Công thức A (Chậm)": {"model_name": "Weibull", "params": {"alpha": 18.0, "beta": 1.25, "Dmax": 98.0}},
        "Công thức B (Trung bình)": {"model_name": "Weibull", "params": {"alpha": 8.5, "beta": 1.20, "Dmax": 99.0}},
        "Công thức C (Nhanh)": {"model_name": "Weibull", "params": {"alpha": 3.5, "beta": 1.15, "Dmax": 100.0}},
    }
    oral_doses = {f: 100.0 for f in form_names}

    res = run_internal_validation(
        selected_formulations=form_names,
        df_oral_dict=df_oral,
        oral_doses_dict=oral_doses,
        diss_models_by_form=diss_models,
        locked_ivivc=locked_ivivc,
        locked_uir_model=locked_uir,
    )

    # 1. Kiểm tra các khóa kết quả có mặt đầy đủ
    assert "overall_mean_PE" in res
    assert "mean_signed_PE_Cmax" in res
    assert "mean_signed_PE_AUC" in res
    assert "overall_mean_signed_PE" in res
    assert "pass_overall_mean" in res

    # 2. Kiểm tra tính toán toán học
    mean_cmax = res["mean_PE_Cmax"]
    mean_auc = res["mean_PE_AUC"]
    overall_mean = res["overall_mean_PE"]
    expected_overall = (mean_cmax + mean_auc) / 2.0
    assert abs(overall_mean - expected_overall) < 1e-4

    # 3. Kiểm tra dòng tổng kết trong summary_df
    df_sum = res["summary_df"]
    assert not df_sum.empty
    last_row = df_sum.iloc[-1]
    assert "TRUNG BÌNH" in str(last_row["Công thức"])
    assert "Sai số TB Công thức (%)" in df_sum.columns
    assert float(last_row["Sai số TB Công thức (%)"]) == round(overall_mean, 2)
    print(f"Internal Validation PASS: Overall Mean %PE = {overall_mean:.2f}%, Bias = {res['overall_mean_signed_PE']:+.2f}%")


def test_external_validation_overall_mean_pe_and_summary_row():
    """Kiểm tra Thẩm định Ngoại: tính Overall Mean %PE, Bias, và dòng tổng kết."""
    ext_demo = get_demo_external_validation_data()

    locked_ivivc = {
        "selected_level_a_model": "Tuyến tính (Linear)",
        "level_a_slope": 0.98,
        "level_a_intercept": 1.2,
        "mean_F_bioavail": 0.85,
        "use_levy_scaling": True,
        "levy_a": 0.20,
        "levy_b": 1.35,
        "selected_formulations": ["Chậm (Slow)", "Trung bình (Medium)", "Nhanh (Fast)"],
    }
    locked_uir = {
        "model_name": "Mô hình 2 ngăn",
        "route": "Tiêm tĩnh mạch Bolus (IV Bolus)",
        "dose": 100.0,
        "macro_pairs": [(3.8, 0.80), (1.6, 0.15)],
        "pk_params": {
            "Vc": 18.5,
            "CL": 4.2,
            "k10": 0.227,
            "k12": 0.12,
            "k21": 0.08,
            "alpha": 0.35,
            "beta": 0.077,
            "A": 3.8,
            "B": 1.6,
        },
    }

    res = run_external_validation(
        locked_ivivc=locked_ivivc,
        locked_uir_model=locked_uir,
        df_ext_diss_dict=ext_demo["df_ext_diss_dict"],
        df_ext_plasma_dict=ext_demo["df_ext_plasma_dict"],
        ext_val_doses_dict=ext_demo["ext_val_doses_dict"],
        selected_formulations=list(ext_demo["df_ext_diss_dict"].keys()),
    )

    # 1. Kiểm tra các khóa kết quả
    assert "overall_mean_PE" in res
    assert "mean_signed_PE_Cmax" in res
    assert "mean_signed_PE_AUC" in res
    assert "overall_mean_signed_PE" in res
    assert "status_code" in res
    assert "conclusion_vi" in res

    # 2. Kiểm tra tính toán toán học
    mean_cmax = res["mean_PE_Cmax"]
    mean_auc = res["mean_PE_AUC"]
    overall_mean = res["overall_mean_PE"]
    expected_overall = (mean_cmax + mean_auc) / 2.0
    assert abs(overall_mean - expected_overall) < 1e-4

    # 3. Kiểm tra dòng tổng kết trong summary_df
    df_sum = res["summary_df"]
    assert not df_sum.empty
    last_row = df_sum.iloc[-1]
    assert "TRUNG BÌNH" in str(last_row["Công thức Kiểm định Ngoại"])
    assert "Sai số TB Công thức (%)" in df_sum.columns
    assert float(last_row["Sai số TB Công thức (%)"]) == round(overall_mean, 2)
    print(f"External Validation PASS: Overall Mean %PE = {overall_mean:.2f}%, Status = {res['status_code']}")


if __name__ == "__main__":
    test_percent_pe_and_signed_pe_math()
    test_internal_validation_overall_mean_pe_and_summary_row()
    test_external_validation_overall_mean_pe_and_summary_row()
    print("ALL TESTS IN test_validation_metrics.py PASSED PERFECTLY!")


if __name__ == '__main__':
    test_funcs = [
        obj for name, obj in list(globals().items())
        if name.startswith('test_') and callable(obj)
    ]
    for fn in test_funcs:
        print(f'Running {fn.__name__} ...', end=' ', flush=True)
        fn()
        print('PASSED')
    print('\nALL VALIDATION METRICS TESTS PASSED!')
