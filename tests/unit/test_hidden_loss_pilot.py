import json
from pathlib import Path
import numpy as np
from scipy.stats import binom

from experiments.hidden_loss import analysis
from experiments.hidden_loss.power_limit import limit

PILOT = Path(analysis.__file__).parent


def test_envelope_and_noise_bound():
    rng = np.random.default_rng(27)
    for n, k in [(115, 2), (500, 4), (248, 8)]:
        w, lo, hi, radius = analysis.design(n, k)
        p, q = rng.random((2, 100))
        a, b = [binom.pmf(np.arange(k+1), k, v[:, None]) for v in (p, q)]
        residual = np.einsum("ti,ij,tj->t", a, w, b) - np.maximum(p-q, 0)
        assert residual.min() >= lo and residual.max() <= hi and radius > 0


def test_field_replays_report():
    retained = json.loads((PILOT/"results.json").read_text())["field"]
    for observed, expected in zip(analysis.field(), retained, strict=True):
        assert observed["block"] == expected["block"] and observed["n"] == expected["n"]
        for m in expected["bounds"]:
            np.testing.assert_allclose(observed["bounds"][m], expected["bounds"][m], atol=1e-6)


def test_testing_limit_against_small_exact_tv():
    n, k, d = 2, 2, .04
    x = np.arange(k+1)
    a = binom.pmf(x, k, .5+d)
    b = binom.pmf(x, k, .5-d)
    c = binom.pmf(x, k, .5)
    tv = .5*np.abs(np.outer(c,c) - (np.outer(a,b)+np.outer(b,a))/2).sum()
    assert .05+tv <= limit(n,k,d)["upper_on_null_certification_probability"] + 1e-12
