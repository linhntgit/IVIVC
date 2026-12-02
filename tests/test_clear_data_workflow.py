import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import unittest
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from core.state_manager import TAB_NAMES
from core.pk_models import fit_all_reference_models
from data.sample_datasets import get_demo_iv_dataframe, get_demo_oral_dict

class TestClearDataWorkflow(unittest.TestCase):
    def test_clear_and_start_from_scratch(self):
        """Simulate clearing data, fitting IV, navigating to Tab 2 with empty oral data, and then filling oral data."""
        at = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=30)
        at.run()
        self.assertFalse(at.exception)

        # 1. Clear all data
        at.session_state["df_iv"] = pd.DataFrame()
        at.session_state["df_oral_dict"] = {
            "Công thức Chậm (Slow)": pd.DataFrame(),
            "Công thức Vừa (Medium)": pd.DataFrame(),
            "Công thức Nhanh (Fast)": pd.DataFrame(),
        }
        at.session_state["df_dissolution_dict"] = {
            "Công thức Chậm (Slow)": pd.DataFrame(),
            "Công thức Vừa (Medium)": pd.DataFrame(),
            "Công thức Nhanh (Fast)": pd.DataFrame(),
        }
        at.session_state["iv_fit_stage"] = None
        at.session_state["locked_uir_model"] = None
        at.session_state["oral_nca_stage"] = None
        at.session_state["deconv_stage"] = None

        # 2. Enter IV data and fit reference models
        df_iv = get_demo_iv_dataframe()
        at.session_state["df_iv"] = df_iv
        fit_res = fit_all_reference_models(df_iv=df_iv, dose=100.0, route="Tiêm tĩnh mạch nhanh (IV Bolus)", weighting="Đồng nhất (w = 1)")
        at.session_state["iv_fit_stage"] = fit_res
        at.session_state["locked_uir_model"] = fit_res["models"][fit_res["best_n_comp"]]

        # 3. Switch to Tab 2 with empty oral data
        at.session_state["persist_active_tab_radio"] = TAB_NAMES[1]
        at.session_state["active_tab"] = TAB_NAMES[1]
        at.run()
        self.assertFalse(at.exception, f"Tab 2 crashed with empty oral data: {at.exception}")

        # 4. Fill oral data and re-run Tab 2
        at.session_state["df_oral_dict"] = get_demo_oral_dict()
        at.run()
        self.assertFalse(at.exception, f"Tab 2 crashed with oral data: {at.exception}")
        self.assertIsNotNone(at.session_state["oral_nca_stage"])
        self.assertIsNotNone(at.session_state["deconv_stage"])

        # 5. Switch through all tabs
        for tab_name in TAB_NAMES:
            at.session_state["persist_active_tab_radio"] = tab_name
            at.session_state["active_tab"] = tab_name
            at.run()
            self.assertFalse(at.exception, f"{tab_name} crashed: {at.exception}")

if __name__ == "__main__":
    unittest.main()
