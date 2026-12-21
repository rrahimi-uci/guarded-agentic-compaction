"""Post hoc fixed-design bound on the probability of certifying no material loss."""
import json
from pathlib import Path

import numpy as np
from scipy.special import logsumexp
from scipy.stats import binom

DIR = Path(__file__).resolve().parent


def limit(n, k, d=0.040002, alpha=.05):
    """Uniform coverage under every sign assignment; constant public covariates."""
    if n % 2 or not 0 < d < .5:
        raise ValueError("Requires complete pairs and a valid perturbation")
    x = np.arange(k + 1)
    null = binom.pmf(x, k, .5)
    plus = binom.pmf(x, k, .5+d)
    minus = binom.pmf(x, k, .5-d)
    pair_null = np.outer(null, null)
    pair_alt = (np.outer(plus, minus) + np.outer(minus, plus)) / 2
    # Product affinity for n/2 independent pairs. TV <= sqrt(1-affinity^2).
    log_affinity = logsumexp((np.log(pair_null) + np.log(pair_alt)) / 2)
    tv_affinity = np.sqrt(-np.expm1(n * log_affinity))
    # Independently check the pair likelihood's second moment.
    second = np.sum(pair_alt**2 / pair_null)
    analytic = ((1 + 4*d*d)**(2*k) + (1 - 4*d*d)**(2*k)) / 2
    np.testing.assert_allclose(second, analytic, atol=1e-12)
    tv_chi = .5 * np.sqrt(np.expm1(n/2 * np.log(second)))
    return {"tasks": n, "repeats": k, "alternative_loss": d/2,
            "upper_on_null_certification_probability": min(1., alpha+min(tv_affinity, tv_chi))}


if __name__ == "__main__":
    rows = [limit((2000//k//4)*4, k) for k in (2,4,8)]
    (DIR/"power_limit.json").write_text(json.dumps(rows, indent=2) + "\n")
