"""Reproduce Specification C, table 7b (global sensitivity, Scenario A).

Each sampled parameter set is run twice, as the baseline and as Scenario A.
Payback is the first reporting time after the investment at which Scenario A's
cumulative net cash passes the baseline's; runs with no payback inside 24
months are coded as 36. Takes several minutes on eight cores.

    python sobol_table_7b.py
"""
from multiprocessing import Pool

import numpy as np
from SALib.analyze import sobol as sobol_analyze
from SALib.sample import sobol as sobol_sample

import coffee_shop_sd as m

N, SEED, NO_PAYBACK = 4096, 1, 36.0
PARAMS = m.default_params()
SCENARIOS = m.scenario_definitions()
NAMES = m.SOBOL_PROBLEM["names"]
INVEST_END = (PARAMS["investment_pulse_time"]
              + PARAMS["investment_pulse_width"])


def run_pair(row):
    p = m._with(PARAMS, **dict(zip(NAMES, row)))
    a = m.run_scenario(m._with(p, **SCENARIOS["A: Invest only"]))
    b = m.run_scenario(m._with(p, **SCENARIOS["Baseline"]))
    gap = a["cum_net_cash"].values - b["cum_net_cash"].values
    t = a["time"].values
    paid = (t > INVEST_END) & (gap > 0.0)
    return (a["customer_base"].iloc[-1],
            t[paid][0] if paid.any() else np.nan,
            a["customer_base"].iloc[-1] - b["customer_base"].iloc[-1])


def indices(y):
    return sobol_analyze.analyze(m.SOBOL_PROBLEM, y, calc_second_order=False,
                                 seed=SEED)["ST"]


def main():
    X = sobol_sample.sample(m.SOBOL_PROBLEM, N, calc_second_order=False,
                            seed=SEED)
    with Pool() as pool:
        r = np.array(pool.map(run_pair, X, chunksize=100))
    customers, payback, gain = r.T
    coded = np.where(np.isnan(payback), NO_PAYBACK, payback)
    st_c, st_p = indices(customers), indices(coded)
    print(f"{len(X):,} parameter sets (N = {N}, seed = {SEED})")
    for i in np.argsort(-st_c):
        print(f"{NAMES[i]:22s} {st_c[i]:.3f}  {st_p[i]:.3f}")
    for label, y in (("Customer base", customers), ("Payback month", coded)):
        print(f"{label}: mean {y.mean():.1f}, p10 {np.percentile(y, 10):.1f}, "
              f"p90 {np.percentile(y, 90):.1f}")
    print(f"A beats baseline on customers: {np.mean(gain > 0):.1%}; "
          f"no payback: {np.mean(np.isnan(payback)):.1%}")


if __name__ == "__main__":
    main()
