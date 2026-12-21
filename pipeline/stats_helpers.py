"""Small stats helpers shared by the analysis scripts."""
import numpy as np
from scipy import stats


def mean_diff_ci(x, y, alpha=0.05):
    """Difference in means x - y with Welch SE and normal-approx CI (large n)."""
    x = np.asarray(x, dtype=float); y = np.asarray(y, dtype=float)
    d = x.mean() - y.mean()
    se = np.sqrt(x.var(ddof=1) / len(x) + y.var(ddof=1) / len(y))
    z = stats.norm.ppf(1 - alpha / 2)
    p = 2 * (1 - stats.norm.cdf(abs(d / se))) if se > 0 else float("nan")
    return dict(mean_treat=float(x.mean()), mean_control=float(y.mean()), diff=float(d), se=float(se),
                ci_low=float(d - z * se), ci_high=float(d + z * se), p_value=float(p),
                rel_lift_pct=float(100 * d / y.mean()) if y.mean() != 0 else None, n_treat=int(len(x)), n_control=int(len(y)))


def prop_diff_ci(successes_t, n_t, successes_c, n_c, alpha=0.05):
    """Two-proportion difference (t - c) with unpooled SE + pooled z-test p-value."""
    p1, p0 = successes_t / n_t, successes_c / n_c
    d = p1 - p0
    se = np.sqrt(p1 * (1 - p1) / n_t + p0 * (1 - p0) / n_c)
    pp = (successes_t + successes_c) / (n_t + n_c)
    se_pool = np.sqrt(pp * (1 - pp) * (1 / n_t + 1 / n_c))
    z = stats.norm.ppf(1 - alpha / 2)
    p = 2 * (1 - stats.norm.cdf(abs(d / se_pool))) if se_pool > 0 else float("nan")
    return dict(rate_treat=float(p1), rate_control=float(p0), diff=float(d), se=float(se),
                ci_low=float(d - z * se), ci_high=float(d + z * se), p_value=float(p),
                rel_lift_pct=float(100 * d / p0) if p0 else None, n_treat=int(n_t), n_control=int(n_c))


def smd(x, y):
    x = np.asarray(x, dtype=float); y = np.asarray(y, dtype=float)
    denom = np.sqrt((x.var(ddof=1) + y.var(ddof=1)) / 2)
    return float((x.mean() - y.mean()) / denom) if denom > 0 else 0.0


def welch_p(x, y):
    t, p = stats.ttest_ind(np.asarray(x, dtype=float), np.asarray(y, dtype=float), equal_var=False)
    return float(p)


def chi2_p(x, y):
    ct = np.array([[x.sum(), len(x) - x.sum()], [y.sum(), len(y) - y.sum()]])
    chi2, p, _, _ = stats.chi2_contingency(ct, correction=False)
    return float(chi2), float(p)


def mde_proportion(p, n_per_arm, power=0.8, alpha=0.05):
    z_a = stats.norm.ppf(1 - alpha / 2); z_b = stats.norm.ppf(power)
    return float((z_a + z_b) * np.sqrt(2 * p * (1 - p) / n_per_arm))


def mde_mean(sd, n_per_arm, power=0.8, alpha=0.05):
    z_a = stats.norm.ppf(1 - alpha / 2); z_b = stats.norm.ppf(power)
    return float((z_a + z_b) * sd * np.sqrt(2 / n_per_arm))
