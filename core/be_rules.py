"""Design, endpoint and decision rules shared by VBE analysis and planning."""
from dataclasses import dataclass
from math import gcd

import numpy as np
from scipy import stats


ABE_LIMITS = (80.0, 125.0)
EMA_NTI_LIMITS = (90.0, 111.11)
EMA_ABEL_THRESHOLD = np.sqrt(np.log1p(0.30**2))
EMA_ABEL_CAP = np.sqrt(np.log1p(0.50**2))
FDA_RSABE_THRESHOLD = 0.294
BE_MODES = ("ABE", "HVD", "NTI", "Custom")


def normalize_be_mode(mode, hvd=False, nti=False):
    if mode in BE_MODES:
        return mode
    if "custom" in str(mode).lower() or "tùy chỉnh" in str(mode).lower():
        return "Custom"
    if nti or "NTI" in str(mode):
        return "NTI"
    return "HVD" if hvd else "ABE"


def get_design_sequences(study_design):
    design = str(study_design).lower()
    if "parallel" in design:
        return ["T", "R"], 1
    if any(label in design for label in ("4-period", "trtr", "full replicate", "2x2x4")):
        return ["TRTR", "RTRT"], 4
    if any(label in design for label in ("3-period", "trr", "partial replicate", "2x3x3")):
        return ["TRR", "RTR", "RRT"], 3
    return ["TR", "RT"], 2


def allocation_weights(allocation, n_sequences):
    try:
        weights = tuple(int(part.strip()) for part in allocation.split(":"))
        if len(weights) == n_sequences and min(weights) > 0:
            divisor = gcd(*weights)
            return tuple(weight // divisor for weight in weights)
    except (AttributeError, ValueError):
        pass
    return None


def sequence_counts(total, weights):
    """Allocate integer counts, resolving remainders in sequence order."""
    block = sum(weights)
    counts = [total * weight // block for weight in weights]
    for index in range(total - sum(counts)):
        counts[index] += 1
    for empty, count in enumerate(counts):
        if count == 0 and total >= len(weights):
            largest = int(np.argmax(counts))
            counts[largest] -= 1
            counts[empty] = 1
    return tuple(counts)


def primary_be_endpoints(regulatory_mode, dosage_form_type):
    is_ir = str(dosage_form_type).upper().startswith(("IR", "IMMEDIATE"))
    if "EMA" in str(regulatory_mode).upper() or is_ir:
        return ["Cmax", "AUC0-t"]
    return ["Cmax", "AUC0-t", "AUC0-inf"]


@dataclass(frozen=True)
class BERule:
    method: str
    limits: tuple[float, float]
    is_ema: bool
    reason: str = ""

    @property
    def uses_scaling(self):
        return self.method in {"EMA ABEL", "FDA RSABE", "FDA NTI"}


def resolve_be_rule(study_design, regulatory_mode, endpoint, *, hvd=False, nti=False,
                    ema_nti_cmax=False, theta_low=None, theta_high=None):
    is_ema = "EMA" in str(regulatory_mode).upper()
    _, periods = get_design_sequences(study_design)
    if nti:
        if is_ema:
            if endpoint.startswith("AUC") or (endpoint == "Cmax" and ema_nti_cmax):
                return BERule("EMA NTI", EMA_NTI_LIMITS, True)
            return BERule("ABE", ABE_LIMITS, True)
        reason = "FDA NTI yêu cầu full replicate 4 kỳ (TRTR / RTRT)." if periods != 4 else ""
        return BERule("FDA NTI", ABE_LIMITS, False, reason)
    if hvd:
        if is_ema and endpoint != "Cmax":
            return BERule("ABE", ABE_LIMITS, True)
        reason = "Tiêu chí HVD cho chỉ tiêu này yêu cầu replicate 3 hoặc 4 kỳ." if periods < 3 else ""
        return BERule("EMA ABEL" if is_ema else "FDA RSABE", ABE_LIMITS, is_ema, reason)
    limits = (theta_low, theta_high) if theta_low is not None and theta_high is not None else ABE_LIMITS
    return BERule("ABE", limits, is_ema)


def fda_scaled_upper_bound(diff, se, s_wr2, df_wr, df_diff, *, nti=False):
    """Howe Approximation I, FDA May 2026 Appendices F and G."""
    theta = (np.log(1.0 / 0.9) / 0.1)**2 if nti else (np.log(1.25) / 0.25)**2
    x = diff**2 - se**2
    boundx = (np.abs(diff) + stats.t.ppf(0.95, df_diff) * se)**2
    y = -theta * s_wr2
    boundy = y * df_wr / stats.chi2.ppf(0.95, df_wr)
    bound = x + y + np.hypot(boundx - x, boundy - y)
    return np.where((df_wr > 0) & (df_diff > 0) & (s_wr2 > 0), bound, np.nan)


def decide_be(rule, diff, se, df, s_wr2=np.nan, df_wr=0, s_wt2=np.nan, df_wt=0):
    """Apply the same rule to scalar trial statistics or arrays of simulated trials."""
    margin = stats.t.ppf(0.95, df) * se
    ci_lo, ci_hi = 100 * np.exp(diff - margin), 100 * np.exp(diff + margin)
    gmr = 100 * np.exp(diff)
    lo, hi = rule.limits
    scaled = False
    ucb = ratio = np.nan
    evaluable = np.isfinite(ci_lo) & np.isfinite(ci_hi) & (df > 0) & (not rule.reason)
    if rule.method == "EMA ABEL":
        swr = np.sqrt(s_wr2)
        scaled = swr > EMA_ABEL_THRESHOLD
        cap = np.minimum(swr, EMA_ABEL_CAP)
        lo = np.where(scaled, 100 * np.exp(-0.760 * cap), lo)
        hi = np.where(scaled, 100 * np.exp(0.760 * cap), hi)
        evaluable &= np.isfinite(swr) & (df_wr > 0)

    if rule.is_ema:
        abe_pass = (ci_lo >= lo) & (ci_hi <= hi)
    else:
        abe_pass = (np.round(ci_lo, 2) >= lo) & (np.round(ci_hi, 2) <= hi)
    pe_pass = (gmr >= 80) & (gmr <= 125)
    passed = abe_pass
    if rule.method == "EMA ABEL":
        passed = abe_pass & (~scaled | pe_pass)
    elif rule.method == "FDA RSABE":
        scaled = np.sqrt(s_wr2) >= FDA_RSABE_THRESHOLD
        ucb = np.where(scaled, fda_scaled_upper_bound(diff, se, s_wr2, df_wr, df), np.nan)
        evaluable &= np.isfinite(s_wr2) & (df_wr > 0) & (~scaled | np.isfinite(ucb))
        passed = np.where(scaled, (ucb <= 0) & pe_pass, abe_pass)
    elif rule.method == "FDA NTI":
        scaled = True
        ucb = fda_scaled_upper_bound(diff, se, s_wr2, df_wr, df, nti=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = np.sqrt(np.divide(s_wt2, s_wr2) / stats.f.ppf(0.05, df_wt, df_wr))
        evaluable &= np.isfinite(ucb) & np.isfinite(ratio) & (df_wt > 0)
        passed = (ucb <= 0) & abe_pass & (ratio <= 2.5)

    return {"evaluable": evaluable, "passed": evaluable & passed, "scaled": scaled,
            "gmr": gmr, "ci_lo": ci_lo, "ci_hi": ci_hi, "lo": lo, "hi": hi,
            "scaled_ucb": ucb, "sd_ratio_ucl": ratio}


def wilson_interval_pct(passes, total):
    if total <= 0:
        return 0., 0.
    z = 1.959963984540054
    fraction = passes / total
    scale = 1 + z**2 / total
    center = (fraction + z**2 / (2 * total)) / scale
    halfwidth = z * np.sqrt(fraction * (1 - fraction) / total + z**2 / (4 * total**2)) / scale
    return float(100 * max(0., center - halfwidth)), float(100 * min(1., center + halfwidth))
