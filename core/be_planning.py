"""Prospective power and sample size for the study's configured PK endpoint."""
from functools import lru_cache
from math import ceil, floor, isclose

import numpy as np
from scipy import stats
from scipy.integrate import quad
from scipy.special import ndtr

from core.be_rules import (
    allocation_weights,
    decide_be,
    get_design_sequences,
    resolve_be_rule,
    sequence_counts,
    wilson_interval_pct,
)


def _crossover_matrices(sequences, counts):
    treatment = np.repeat([[drug == "T" for drug in seq] for seq in sequences], counts, axis=0)
    n, periods = treatment.shape
    period = np.broadcast_to(np.eye(periods)[:, 1:], (n, periods, periods - 1))
    x = np.concatenate([treatment[..., None], period], axis=2)
    x -= x.mean(axis=1, keepdims=True)
    x = x.reshape(n * periods, periods)
    return treatment, x, np.linalg.inv(x.T @ x)


def _fda_contrast_factor(counts):
    return np.mean(1.0 / np.array(counts)) / len(counts)


def _exact_power(sequences, counts, sigma_r, sigma_t, delta, rule):
    n = sum(counts)
    periods = len(sequences[0])
    if periods == 1:
        variance = sigma_r**2 * sum(1.0 / count for count in counts)
        df = n - 2
    elif periods > 2 and not rule.is_ema:
        k_t = sequences[0].count("T")
        variance = (sigma_t**2 / k_t + sigma_r**2 / (periods - k_t)) * _fda_contrast_factor(counts)
        df = n - len(sequences)
    else:
        _, _, xtx_inv = _crossover_matrices(sequences, counts)
        variance = sigma_r**2 * xtx_inv[0, 0]
        df = n * (periods - 1) - periods

    low, high = rule.limits
    if not rule.is_ema:
        # The FDA ABE decision compares CI endpoints rounded to 0.01%.
        low, high = ceil(low * 100 - 1e-9) / 100 - 0.005, floor(high * 100 + 1e-9) / 100 + 0.005
    low, high = np.log(np.array([low, high]) / 100)
    se = np.sqrt(variance)
    critical = stats.t.ppf(0.95, df)

    def density(u):
        margin = critical * np.sqrt(u / df)
        acceptance = ndtr((high - delta) / se - margin) - ndtr((low - delta) / se + margin)
        return max(0., acceptance) * stats.chi2.pdf(u, df)

    return 100 * quad(density, stats.chi2.ppf(1e-12, df), stats.chi2.ppf(1 - 1e-12, df), epsabs=1e-8)[0]


def _simulate_fda(rng, size, sequences, counts, sigma_r, sigma_t, delta, rule):
    # In a complete replicate, the subject mean contrast and the two within-
    # treatment differences are independent under the planning residual model.
    periods = len(sequences[0])
    k_t = sequences[0].count("T")
    df = sum(counts) - len(counts)
    variance_i = sigma_t**2 / k_t + sigma_r**2 / (periods - k_t)
    variance_mean = variance_i * _fda_contrast_factor(counts)
    diff = rng.normal(delta, np.sqrt(variance_mean), size)
    se = np.sqrt(variance_mean * rng.chisquare(df, size) / df)
    swr2 = sigma_r**2 * rng.chisquare(df, size) / df
    swt2 = sigma_t**2 * rng.chisquare(df, size) / df if rule.method == "FDA NTI" else np.nan
    return decide_be(rule, diff, se, df, swr2, df, swt2, df)["passed"]


def _ema_simulator(sequences, counts, sigma_r, sigma_t, delta, rule):
    treatment, x, xtx_inv = _crossover_matrices(sequences, counts)
    n, periods = treatment.shape
    df = n * (periods - 1) - periods
    sigma = np.where(treatment, sigma_t, sigma_r)
    scaled = rule.method == "EMA ABEL"
    if scaled:
        # Same period-adjusted R-only regression as the observed-data analysis.
        subject, ref_period = np.where(~treatment)
        first, second = ref_period.reshape(n, 2).T
        period_diff = np.eye(periods)[first] - np.eye(periods)[second]
        u, singular, _ = np.linalg.svd(period_diff, full_matrices=False)
        r_basis = u[:, singular > singular[0] * 1e-12]
        df_wr = n - r_basis.shape[1]

    def simulate(rng, size):
        y = rng.normal(size=(size, n, periods)) * sigma
        y -= y.mean(axis=2, keepdims=True)
        y_flat = y.reshape(size, n * periods)
        xty = np.einsum("bn,nk->bk", y_flat, x)
        beta = xty @ xtx_inv
        rss = np.einsum("bn,bn->b", y_flat, y_flat) - np.einsum("bk,bk->b", xty, beta)
        se = np.sqrt(np.maximum(rss, 0) * xtx_inv[0, 0] / df)
        if scaled:
            r_diff = y[:, subject[::2], first] - y[:, subject[::2], second]
            fitted = r_diff @ r_basis
            r_rss = np.einsum("bn,bn->b", r_diff, r_diff) - np.einsum("bk,bk->b", fitted, fitted)
            return decide_be(rule, delta + beta[:, 0], se, df, np.maximum(r_rss, 0) / (2 * df_wr), df_wr)["passed"]
        return decide_be(rule, delta + beta[:, 0], se, df)["passed"]

    return simulate


@lru_cache(maxsize=128)
def plan_be_sample_size(n_subjects, target_power_pct, gmr_pct, cv_pct,
                        dropout_pct=0., study_design='2x2 Crossover (TR / RT)',
                        allocation=None, theta_low=80., theta_high=125.,
                        scaled=False, max_n=240, *, regulatory_mode='EMA', endpoint='Cmax',
                        nti=False, ema_nti_cmax=False, cv_test_pct=None, seed=202607,
                        min_simulations=2048, max_simulations=32768):
    """Plan one endpoint under specified true GMR and PK variability.

    N is recruited; power with dropout is conditional on expected retention.
    Scaled/heterogeneous simulations assume complete profiles for those retained,
    independent within-subject errors and no subject-by-formulation interaction.
    """
    cv_test_pct = cv_pct if cv_test_pct is None else cv_test_pct
    values = [target_power_pct, gmr_pct, cv_pct, cv_test_pct, dropout_pct, theta_low, theta_high]
    if not all(np.isfinite(x) for x in values):
        return {'supported': False, 'reason': 'Các giả định phải là số hữu hạn.'}
    if not (0 < target_power_pct < 100 and gmr_pct > 0 and min(cv_pct, cv_test_pct) > 0
            and 0 <= dropout_pct < 100 and 0 < theta_low < theta_high
            and n_subjects > 0 and max_n > 0 and seed >= 0 and 0 < min_simulations <= max_simulations):
        return {'supported': False, 'reason': 'Power, GMR, CV, dropout, N hoặc giới hạn BE không hợp lệ.'}
    sequences, periods = get_design_sequences(study_design)
    allocation = ':'.join(['1'] * len(sequences)) if allocation is None else allocation
    weights = allocation_weights(allocation, len(sequences))
    if weights is None:
        return {'supported': False, 'reason': f'Nhập {len(sequences)} số nguyên dương phân cách bằng dấu hai chấm.'}
    rule = resolve_be_rule(study_design, regulatory_mode, endpoint, hvd=scaled, nti=nti,
                           ema_nti_cmax=ema_nti_cmax, theta_low=theta_low, theta_high=theta_high)
    if rule.reason:
        return {'supported': False, 'reason': rule.reason, 'rule': rule.method}
    if periods <= 2 and not isclose(cv_pct, cv_test_pct):
        return {'supported': False, 'reason': 'Thiết kế này dùng một CV chung cho T và R.'}
    simulate = rule.uses_scaling or (rule.is_ema and not isclose(cv_pct, cv_test_pct))
    minimum = 24 if scaled and not nti and not rule.is_ema else 12
    block = sum(weights)
    sigma_r, sigma_t = np.sqrt(np.log1p((np.array([cv_pct, cv_test_pct]) / 100)**2))
    delta = np.log(gmr_pct / 100)
    retention = 1 - dropout_pct / 100

    def power(counts, confirmation=False):
        if min(counts) < 2:
            return np.nan, np.nan, np.nan, 0
        if not simulate:
            estimate = _exact_power(sequences, counts, sigma_r, sigma_t, delta, rule)
            return estimate, estimate, estimate, 0
        ema_sim = _ema_simulator(sequences, counts, sigma_r, sigma_t, delta, rule) if rule.is_ema else None
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(confirmation), *counts]))
        size = passes = 0
        next_size = max_simulations if confirmation else min_simulations
        while True:
            while size < next_size:
                batch = min(512, next_size - size)
                outcomes = (ema_sim(rng, batch) if ema_sim else
                            _simulate_fda(rng, batch, sequences, counts, sigma_r, sigma_t, delta, rule))
                size += batch
                passes += int(np.count_nonzero(outcomes))
            ci_low, ci_high = wilson_interval_pct(passes, size)
            estimate = 100 * passes / size, ci_low, ci_high, size
            if size == max_simulations or not estimate[1] <= target_power_pct <= estimate[2]:
                return estimate
            next_size = min(size * 2, max_simulations)

    completers = floor(n_subjects * retention + 1e-10)
    recruited_counts = sequence_counts(n_subjects, weights)
    current_counts = sequence_counts(completers, recruited_counts) if completers >= len(sequences) else (0,) * len(sequences)
    current, current_low, current_high, current_sims = power(current_counts)
    first_block = max(ceil(minimum / block), ceil(2 / min(weights)))
    candidate = required = required_power = prior_power = None
    unresolved_lower = None
    if simulate:
        # Evaluate all earlier allocation blocks: sampled scaling need not be monotone.
        for n in range(first_block * block, max_n + 1, block):
            counts = sequence_counts(n, weights)
            result = power(counts)
            if result[1] >= target_power_pct:
                candidate = n
                confirmed = power(counts, confirmation=True)
                if confirmed[1] >= target_power_pct:
                    required, required_power = n, confirmed
                    if n > first_block * block:
                        prior_power = power(sequence_counts(n - block, weights), confirmation=True)
                        if prior_power[2] >= target_power_pct and unresolved_lower is None:
                            unresolved_lower = n - block
                    break
                result = confirmed
            if result[2] >= target_power_pct and unresolved_lower is None:
                unresolved_lower = n
            prior_power = result
    elif rule.limits[0] < gmr_pct < rule.limits[1] and first_block <= max_n // block:
        left, right = first_block, max_n // block
        if power(sequence_counts(right * block, weights))[0] >= target_power_pct:
            while left < right:
                mid = (left + right) // 2
                if power(sequence_counts(mid * block, weights))[0] >= target_power_pct:
                    right = mid
                else:
                    left = mid + 1
            required = left * block
            required_power = power(sequence_counts(required, weights))
            if left > first_block:
                prior_power = power(sequence_counts(required - block, weights))

    recruited = ceil(required / retention / block - 1e-12) * block if required else None
    analysis_model = ('Tương phản nội cá thể hiệu chỉnh theo trình tự' if periods > 2 and not rule.is_ema
                      else 'ANOVA hiệu chỉnh theo cá thể và kỳ' if periods > 1 else 'TOST hai nhóm, phương sai chung')
    return dict(supported=True, rule=rule.method, uses_scaling=rule.uses_scaling, endpoint=endpoint,
                method='Monte Carlo' if simulate else 'TOST', analysis_model=analysis_model,
                target_power_pct=target_power_pct,
                power_pct=current, power_ci95=(current_low, current_high) if simulate else None,
                simulations=current_sims, seed=seed, expected_sequence_counts=dict(zip(sequences, current_counts)),
                expected_completers=completers, required_completers=required, recommended_recruits=recruited,
                required_power=required_power, previous_block_power=prior_power,
                unresolved_lower_n=unresolved_lower, unconfirmed_candidate=candidate if required is None else None,
                adequate=bool(current_low >= target_power_pct and completers >= minimum),
                gmr_pct=gmr_pct, cv_pct=cv_pct, cv_test_pct=cv_test_pct,
                theta_low=rule.limits[0], theta_high=rule.limits[1], dropout_pct=dropout_pct,
                alpha=.05, study_design=study_design, allocation=allocation, max_n=max_n, minimum=minimum)
