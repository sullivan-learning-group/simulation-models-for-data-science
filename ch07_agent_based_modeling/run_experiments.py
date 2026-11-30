"""Template A Section 8 + Template C Sections 3-7: full experiment run.

Outputs land in ./results/ as CSV/NPZ for the figure scripts and the
validation report.
"""
import os
import numpy as np
import pandas as pd
from coffee_shop_abm import run_replication, PARAMS, SCENARIOS

os.makedirs("results", exist_ok=True)
SHOPS = ["owner", "chain", "artisan"]


def core_runs():
    all_summaries = []
    for sc in SCENARIOS:
        dfs, sums, spatials = [], [], []
        for i in range(30):
            df, s, sp = run_replication(sc, seed=42 + i)
            dfs.append(df)
            sums.append(s)
            spatials.append(sp)
        sums = pd.DataFrame(sums)
        all_summaries.append(sums)
        arrs = {}
        for name in SHOPS:
            col = f"share_{name}"
            if col in dfs[0] and not dfs[0][col].isna().all():
                arrs[f"share_{name}"] = np.stack([d[col].values for d in dfs])
                arrs[f"price_{name}"] = np.stack(
                    [d[f"price_{name}"].values for d in dfs])
        arrs["skip"] = np.stack([d["skip_count"].values for d in dfs])
        np.savez_compressed(f"results/traj_{sc}.npz", **arrs)
        dfs[0].to_csv(f"results/rep42_{sc}.csv")
        if sc == "quality_positioning":
            pd.DataFrame(spatials[0], columns=["x", "y", "dominant"]).to_csv(
                "results/spatial_qp42.csv", index=False)
        print(f"[core] {sc}: owner median share12 = "
              f"{sums.get('share12_owner', pd.Series([np.nan])).median():.3f}, "
              f"war freq = {sums['price_war_any'].mean():.2f}")
    pd.concat(all_summaries).to_csv("results/summaries_core.csv", index=False)


def convergence():
    s = pd.read_csv("results/summaries_core.csv")
    qp = s[s.scenario == "quality_positioning"]["share12_owner"].values
    rows = [{"replications": n, "cum_mean": qp[:n].mean()}
            for n in (5, 10, 15, 20, 25, 30)]
    pd.DataFrame(rows).to_csv("results/convergence.csv", index=False)
    print("[convergence]", [f"{r['replications']}:{r['cum_mean']:.3f}"
                            for r in rows])


def sensitivity():
    sweeps = {
        "qpref_bounds": [(0.1, 0.7), (0.5, 1.1)],
        "loyalty_weight": [0.15, 0.45],
        "purchase_threshold": [-0.45, -0.15],
        "distance_weight": [0.025, 0.10],
        "p_wom": [0.05, 0.20],
    }
    rows = []
    for pname, (lo, hi) in sweeps.items():
        for label, val in [("low", lo), ("high", hi)]:
            p = dict(PARAMS)
            p[pname] = val
            shares, wars = [], []
            for i in range(10):
                _, s, _ = run_replication("quality_positioning", seed=42 + i,
                                          params=p)
                shares.append(s["share12_owner"])
                wars.append(s["price_war_any"])
            rows.append(dict(parameter=pname, level=label, value=str(val),
                             owner_share=np.mean(shares),
                             war_freq=np.mean(wars)))
            print(f"[sens] {pname}={val}: owner={np.mean(shares):.3f}")
    pd.DataFrame(rows).to_csv("results/sensitivity.csv", index=False)


def scale():
    rows = []
    for n in (200, 500, 1000):
        shares, wars = [], []
        for i in range(10):
            _, s, _ = run_replication("quality_positioning", seed=42 + i,
                                      n_customers=n)
            shares.append(s["share12_owner"])
            wars.append(s["price_war_any"])
        rows.append(dict(population=n, owner_share=np.mean(shares),
                         war_freq=np.mean(wars)))
        print(f"[scale] n={n}: owner={np.mean(shares):.3f}")
    pd.DataFrame(rows).to_csv("results/scale.csv", index=False)


def maxd_probe():
    """Spec-variant probe: max_distance mean 15 instead of 8 (a proposed
    spec revision — mean 8 leaves ~43% of customers unable to reach any
    shop on a 50x50 grid)."""
    rows = []
    p = dict(PARAMS, maxd_mean=15.0)
    for sc in ("quality_positioning", "competitive_pricing"):
        shares, wars, skips = [], [], []
        for i in range(10):
            df, s, _ = run_replication(sc, seed=42 + i, params=p)
            shares.append(s["share12_owner"])
            wars.append(s["price_war_any"])
            skips.append(df["skip_count"].tail(30).mean() / 500)
        rows.append(dict(scenario=sc, owner_share=np.mean(shares),
                         war_freq=np.mean(wars), skip_frac=np.mean(skips)))
        print(f"[probe maxd=15] {sc}: owner={np.mean(shares):.3f}, "
              f"war={np.mean(wars):.2f}, skip={np.mean(skips):.2f}")
    pd.DataFrame(rows).to_csv("results/probe_maxd15.csv", index=False)


def delayed_entry_probe():
    """Spec-variant probe: the incumbents trade alone for 120 days and the
    owner enters on day 120, so the incumbents arrive with accumulated
    loyalty. Reports mean and median because the chapter and Template C
    quote different statistics for this run."""
    rows = []
    p = dict(PARAMS, entry_step=120)
    for sc in ("quality_positioning", "competitive_pricing"):
        shares, wars = [], []
        for i in range(30):
            _, s, _ = run_replication(sc, seed=42 + i, params=p)
            shares.append(s["share12_owner"])
            wars.append(s["price_war_any"])
        rows.append(dict(scenario=sc, owner_share_mean=np.mean(shares),
                         owner_share_median=np.median(shares),
                         war_freq=np.mean(wars)))
        print(f"[probe entry=120] {sc}: owner mean={np.mean(shares):.3f}, "
              f"median={np.median(shares):.3f}, war={np.mean(wars):.2f}")
    pd.DataFrame(rows).to_csv("results/probe_delayed_entry.csv", index=False)


if __name__ == "__main__":
    core_runs()
    convergence()
    sensitivity()
    scale()
    maxd_probe()
    delayed_entry_probe()
    print("done")
