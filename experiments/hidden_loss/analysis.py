"""Finite-benchmark simultaneous-in-endpoints bounds for hidden loss."""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
from scipy.stats import beta, binom

DIR = Path(__file__).resolve().parent
ALPHA = 0.05
METHODS = ("poly", "plugin", "flip", "binomial", "mean_only")


@lru_cache(None)
def design(n, k):
    """Minimize a uniform bias bound plus both concentration radii."""
    m = 48
    grid = np.linspace(0, 1, m + 1)
    basis = binom.pmf(np.arange(k + 1), k, grid[:, None])
    matrix = np.kron(basis, basis)
    target = np.maximum(grid[:, None] - grid, 0).ravel()
    dim = (k + 1) ** 2
    # Variables are the count-pair coefficients, the grid envelope width and
    # the largest change in a coefficient between adjacent count pairs.
    ones = np.ones(len(target))
    zeros = np.zeros(len(target))
    upper = np.column_stack([matrix, -ones, zeros])
    lower = np.column_stack([-matrix, zeros, zeros])
    axes = np.eye(dim).reshape(k + 1, k + 1, dim)
    diffs = np.vstack([np.diff(axes, axis=i).reshape(-1, dim) for i in (0, 1)])
    signed = np.vstack([diffs, -diffs])
    lipschitz = np.column_stack([signed, np.zeros(len(signed)), -np.ones(len(signed))])
    conc = np.sqrt(k * np.log(2 / ALPHA) / n)
    interp = k * (k - 1) / (2 * m**2)
    opt = linprog(np.r_[np.zeros(dim), 1., 2 * (conc + interp)],
                  A_ub=np.vstack([upper, lower, lipschitz]),
                  b_ub=np.r_[target, -target, np.zeros(len(signed))],
                  bounds=[(None, None)] * dim + [(0, None)] * 2, method="highs")
    if not opt.success:
        raise RuntimeError(opt.message)
    weights = opt.x[:dim].reshape(k + 1, k + 1)
    # Use achieved constraints, including LP solver tolerances.
    residual = matrix @ weights.ravel() - target
    c = max(np.max(np.abs(np.diff(weights, axis=i))) for i in (0, 1))
    bias_lo = residual.min() - c * interp - 1e-10
    bias_hi = residual.max() + c * interp + 1 / (4 * m) + 1e-10
    fine = np.linspace(0, 1, 301)
    B = binom.pmf(np.arange(k + 1), k, fine[:, None])
    checked = B @ weights @ B.T - np.maximum(fine[:, None] - fine, 0)
    assert checked.min() >= bias_lo - 1e-9 and checked.max() <= bias_hi + 1e-9
    return weights, bias_lo, bias_hi, c * conc


@lru_cache(None)
def task_limits(n, k):
    x = np.arange(k + 1)
    tail = ALPHA / (4 * n)
    low = np.r_[0., beta.ppf(tail, x[1:], k - x[1:] + 1)]
    high = np.r_[beta.isf(tail, x[:-1] + 1, k - x[:-1]), 1.]
    return low, high


def intervals(old, new, k):
    n = old.shape[-1]
    p, q = old / k, new / k
    mean = (p - q).mean(axis=-1)
    plugin = np.maximum(p - q, 0).mean(axis=-1)
    flip = (p * (1 - q)).mean(axis=-1)
    r = np.sqrt(np.log(2 / ALPHA) / (n * k))
    w, lo_bias, hi_bias, rad = design(n, k)
    poly = w[old, new].mean(axis=-1)
    low, high = task_limits(n, k)
    bounds = {
        "poly": (poly - hi_bias - rad, poly - lo_bias + rad),
        "plugin": (plugin - 1 / np.sqrt(8*k) - r, plugin+r),
        "flip": (mean-r, flip+r),
        "binomial": (np.maximum(low[old]-high[new], 0).mean(axis=-1),
                     np.maximum(high[old]-low[new], 0).mean(axis=-1)),
        "mean_only": (mean-r, np.ones_like(mean)),
    }
    return {m: np.clip(np.stack(v, axis=-1), 0, 1) for m, v in bounds.items()}


def simulation():
    rng = np.random.default_rng(20261217)
    records = []
    for k in (2, 4, 8):
        n = (2000 // k // 4) * 4
        p = np.resize([.2, .4, .6, .8], n)
        for scenario in ("unchanged", "balanced", "uniform"):
            q = p.copy()
            if scenario == "balanced":
                q[1::4] += .2
                q[2::4] -= .2
            if scenario == "uniform":
                q -= .1
            truth = np.maximum(p-q, 0).mean()
            old = rng.binomial(k, p, (2000, n))
            new = rng.binomial(k, q, (2000, n))
            for method, b in intervals(old, new, k).items():
                l, u = b.T
                records.append(dict(scenario=scenario, k=k, n=n, truth=truth, method=method,
                    mean_lower=l.mean(), mean_upper=u.mean(), mean_width=(u-l).mean(),
                    coverage=np.mean((l<=truth+1e-12) & (truth<=u+1e-12)),
                    certify_two_points=np.mean(u<=.02), detect_loss=np.mean(l>0)))
    return records


def field():
    grades = json.loads((DIR/"grades.json").read_text())
    out = []
    for domain, before, after, k, offset in [
        ("swe","nano","r2e",4,5), ("retail","gpt-4o","sonnet-35-new",2,2)
    ]:
        data = grades[domain]
        ids = sorted(data[before])
        a, b = (np.array([data[c][i] for i in ids]) for c in [before, after])
        for block, first, second in [("primary",a[:,:k],b[:,:k]),
                                   ("replication",a[:,offset:offset+k],b[:,offset:offset+k]),
                                   ("unchanged",a[:,:k],a[:,offset:offset+k])]:
            x, y = first.sum(1), second.sum(1)
            out.append(dict(domain=domain, block=block, n=len(x), k=k, old_success=first.mean(),
                new_success=second.mean(), raw_flip=(x/k*(1-y/k)).mean(),
                raw_plugin=np.maximum((x-y)/k,0).mean(),
                bounds={m:v.tolist() for m,v in intervals(x,y,k).items()}))
    return out


if __name__ == "__main__":
    report = dict(simulation=simulation(), field=field())
    (DIR / "results.json").write_text(json.dumps(report, indent=2) + "\n")
