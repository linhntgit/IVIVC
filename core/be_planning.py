"""Prospective fixed-limit ABE planning, separate from observed-data power."""
from functools import lru_cache
from math import ceil, gcd
import numpy as np
from scipy import stats
from scipy.integrate import quad


@lru_cache(maxsize=256)
def plan_be_sample_size(n_subjects, target_power_pct, gmr_pct, cv_pct,
                        dropout_pct=0., study_design='2x2 Crossover (TR / RT)',
                        allocation='1:1', theta_low=80., theta_high=125.,
                        scaled=False, max_n=240):
    """Exact TOST integration under a normal, common-variance fixed-limit model.

    N denotes total recruited subjects. Dropout inflation uses expected complete
    subjects, not an assurance probability. No scaled-BE or replicate shortcut.
    """
    values = [target_power_pct, gmr_pct, cv_pct, dropout_pct, theta_low, theta_high]
    if not all(np.isfinite(x) for x in values):
        return {'supported': False, 'reason': 'Các giả định phải là số hữu hạn.'}
    if not (0 < target_power_pct < 100 and 0 < gmr_pct and cv_pct > 0
            and 0 <= dropout_pct < 100 and 0 < theta_low < theta_high):
        return {'supported': False, 'reason': 'Power, GMR, CV, dropout hoặc giới hạn BE không hợp lệ.'}
    if scaled or 'Replicate' in study_design:
        return {'supported': False, 'reason':
                'Replicate/RSABE/NTI FDA cần lập cỡ mẫu bằng mô phỏng đúng mô hình và tiêu chí BE. '
                'Dùng Power mục tiêu để đối chiếu P(BE) đa thử nghiệm; chưa có đề xuất N giải tích cho chế độ này.'}
    try:
        raw = [int(v.strip()) for v in allocation.split(':')]
        if len(raw) != 2 or min(raw) <= 0:
            raise ValueError
        common = gcd(*raw)
        weights = [v // common for v in raw]
    except (ValueError, TypeError):
        return {'supported': False, 'reason': 'Nhập tỷ lệ phân bổ gồm hai số nguyên dương, ví dụ 1:1 hoặc 2:1.'}
    block = sum(weights)
    alpha = .05
    sigma = np.sqrt(np.log1p((cv_pct / 100.) ** 2))
    delta = np.log(gmr_pct / 100.)
    low, high = np.log(theta_low / 100.), np.log(theta_high / 100.)

    def power(n):
        if n < 4:
            return 0.
        # Round expected completers down in each group/sequence.
        a = int(n * weights[0] / block)
        b = n - a
        if min(a, b) < 2:
            return 0.
        df = n - 2
        factor = (1 / a + 1 / b) * (1. if 'Parallel' in study_design else .5)
        se = sigma * np.sqrt(factor)
        critical = stats.t.ppf(1 - alpha, df)
        # Conditional acceptance over independent variance estimator U/df.
        def density(u):
            margin = critical * np.sqrt(u / df)
            acceptance = stats.norm.cdf((high - delta) / se - margin) - stats.norm.cdf((low - delta) / se + margin)
            return max(0., acceptance) * stats.chi2.pdf(u, df)
        return 100 * quad(density, 0., stats.chi2.ppf(1 - 1e-12, df), epsabs=1e-8)[0]

    completers = int(np.floor(n_subjects * (1 - dropout_pct / 100.)))
    current = power(completers)
    minimum = max(ceil(12 / block), ceil(2 / min(weights)))
    left, right = minimum, max_n // block
    required = None
    if low < delta < high and left <= right and power(right * block) >= target_power_pct:
        while left < right:
            mid = (left + right) // 2
            if power(mid * block) >= target_power_pct:
                right = mid
            else:
                left = mid + 1
        required = left * block
    recruited = ceil(required / (1 - dropout_pct / 100.) / block) * block if required else None
    return dict(supported=True, target_power_pct=target_power_pct, power_pct=current,
                expected_completers=completers, required_completers=required,
                recommended_recruits=recruited, adequate=current >= target_power_pct and completers >= 12,
                gmr_pct=gmr_pct, cv_pct=cv_pct, theta_low=theta_low, theta_high=theta_high,
                dropout_pct=dropout_pct, alpha=alpha, study_design=study_design,
                allocation=allocation, max_n=max_n)
