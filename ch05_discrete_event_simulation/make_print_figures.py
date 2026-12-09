"""Build Figures 5-4 to 5-7 of Chapter 5 at print size into print_figures/.

The plots follow the book's print style: 4.8 in. wide, 300 dpi, grayscale,
8pt DejaVu Sans, no top or right spines, and one bold line that states
the point of the figure.

This script reuses the simulation in coffee_shop_des.py unchanged, so the
numbers match the chapter. It runs the 50 replications itself, rather
than calling run_scenario(), because the wait time histograms pool the
customers from every replication and run_scenario() keeps only the first.

  queue_over_time.png      Figure 5-4  line length, one day, Baseline and A
  wait_histograms.png      Figure 5-5  rush waits pooled over 50 replications
  scenario_comparison.png  Figure 5-6  KPIs and cost with 95% intervals
  utilization_heatmap.png  Figure 5-7  utilization by window and scenario

Run from this folder: python make_print_figures.py
"""
import os
import sys

from coffee_shop_des import *          # simulation, constants, plt, np, pd
from coffee_shop_des import (SCENARIOS, N_REPLICATIONS, BASE_SEED, WARMUP,
                             SIM_DURATION, BALK_THRESHOLD, OPEN_HOUR, RUSH,
                             run_single_replication, summarize_replication,
                             ci_95)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "print_figures")
MAX_W_IN, MAX_H_IN, MIN_DPI = 4.8, 7.0, 150
W = 4.8
DPI = 300
P90_TARGET = 5.0      # minutes
BUDGET = 350          # dollars per day

DARK, MID, LIGHT, PALE = "#1a1a1a", "#555555", "#9a9a9a", "#d9d9d9"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8,
    "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": DARK, "axes.labelcolor": DARK,
    "xtick.color": DARK, "ytick.color": DARK,
})

SHORT = {"Baseline": "Baseline", "A: Rush boost": "A",
         "B: All-day 3": "B", "C: Process improvement": "C"}


def _save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=DPI, facecolor="white")
    plt.close(fig)


def _clock(minute):
    """Minutes after opening as a clock label, for example 120 -> '9 AM'."""
    hour = OPEN_HOUR + minute // 60
    suffix = "AM" if hour < 12 else "PM"
    return f"{hour if hour <= 12 else hour - 12} {suffix}"


def simulate():
    """Run every scenario and keep what the four figures need."""
    summaries, customers, traces = {}, {}, {}
    for name, scenario in SCENARIOS.items():
        print(f"running {name} ...")
        rows, served = [], []
        for i in range(N_REPLICATIONS):
            df, trace = run_single_replication(scenario, BASE_SEED + i)
            in_rush = df[(df["arrival_time"] >= RUSH[0])
                         & (df["arrival_time"] < RUSH[1])
                         & (df["outcome"] == "served")]
            row = summarize_replication(df, scenario)
            row["mean_rush"] = in_rush["wait_time"].mean()
            rows.append(row)
            served.append(in_rush)
            if i == 0:
                traces[name] = trace
        summaries[name] = pd.DataFrame(rows)
        customers[name] = pd.concat(served, ignore_index=True)
    return summaries, customers, traces


def plot_queue_over_time(traces):
    """Line length through one simulated day, Baseline above Scenario A."""
    panels = [("Baseline", "Baseline: two baristas"),
              ("A: Rush boost", "Scenario A: a third barista from 7 AM to 9 AM")]
    fig, axes = plt.subplots(2, 1, figsize=(W, 3.5), sharex=True, sharey=True)
    peaks = {}
    for ax, (name, label) in zip(axes, panels):
        t = np.array([m for m, _ in traces[name] if m <= SIM_DURATION])
        q = np.array([n for m, n in traces[name] if m <= SIM_DURATION])
        peaks[name] = int(q[t <= 120].max())
        ax.axvspan(0, 120, color=PALE, alpha=0.6, lw=0)
        ax.step(t, q, where="post", color=DARK, lw=0.8)
        ax.axhline(BALK_THRESHOLD, color=MID, ls="--", lw=1.0)
        ax.text(132, 5.6, label, ha="left", va="center")
        ax.set_ylim(0, 9)
        ax.set_yticks([0, 2, 4, 6, 8])
        ax.set_ylabel("Customers waiting")
    axes[0].text(37, 7.0, "morning\nrush", ha="center", va="center",
                 color=MID, linespacing=1.15)
    axes[0].text(SIM_DURATION, BALK_THRESHOLD - 0.35,
                 f"balk threshold: {BALK_THRESHOLD} waiting", ha="right",
                 va="top", color=MID)
    ticks = list(range(0, SIM_DURATION + 1, 120))
    axes[1].set_xticks(ticks)
    axes[1].set_xticklabels([_clock(m) for m in ticks])
    axes[1].set_xlim(0, SIM_DURATION)
    axes[1].set_xlabel("Time of day")
    axes[0].set_title(
        f"The morning rush builds a line of up to "
        f"{peaks['Baseline']} customers",
        loc="left", fontweight="bold", pad=6)
    fig.tight_layout(h_pad=0.8)
    _save(fig, "queue_over_time.png")
    return peaks


def plot_wait_histograms(customers, summaries):
    """Waits of customers served in the rush, pooled over all replications."""
    edges = np.arange(0, 17, 1)                 # the last bin holds 15+
    fig, axes = plt.subplots(4, 1, figsize=(W, 5.0), sharex=True, sharey=True)
    top = 0
    for df in customers.values():
        w = df["wait_time"].to_numpy()
        top = max(top, 105 * np.histogram(np.clip(w[w > 0], None, 15.5), bins=edges)[0].max() / len(w))
    print("top", top)
    for ax, (name, df) in zip(axes, customers.items()):
        wait = df["wait_time"].to_numpy()
        waited = np.clip(wait[wait > 0], None, 15.5)
        share = 100 * np.histogram(waited, bins=edges)[0] / len(wait)
        ax.bar(edges[:-1], share, width=1, align="edge", color=LIGHT,
               edgecolor="white", linewidth=0.4)
        mean = summaries[name]["mean_rush"].mean()
        p90 = summaries[name]["p90_rush"].mean()
        ax.axvline(mean, color=DARK, lw=1.0)          # solid: mean
        ax.axvline(p90, color=DARK, lw=1.0, ls="--")  # dashed: P90
        no_wait = 100 * (wait == 0).mean()
        ax.text(0.99, 0.97,
                f"{name}\n{no_wait:.0f}% served with no wait (not drawn)\n"
                f"mean {mean:.1f} min, P90 {p90:.1f} min",
                transform=ax.transAxes, ha="right", va="top",
                linespacing=1.3)
        ax.set_xlim(0, 16)
        ax.set_ylim(0, top)
        ax.set_yticks([0, 5, 10])
    axes[-1].set_xticks([0, 5, 10, 15])
    axes[-1].set_xticklabels(["0", "5", "10", "15+"])
    axes[-1].set_xlabel("Wait time (min)")
    fig.supylabel("Share of rush customers (%)", fontsize=8, x=0.03)
    fig.suptitle("In the rush, the long right tail of waits sets the P90",
                 x=0.02, ha="left", fontsize=8, fontweight="bold")
    fig.tight_layout(rect=(0.03, 0, 1, 0.975), h_pad=0.7)
    _save(fig, "wait_histograms.png")


def plot_scenario_comparison(summaries):
    """Three KPIs with 95% confidence intervals, and the daily labor cost."""
    names = list(summaries)
    x = np.arange(len(names))
    panels = [("mean_wait", "Mean wait (min)", 1.0, None, None),
              ("p90_rush", "Rush P90 wait (min)", 1.0, P90_TARGET,
               f"{P90_TARGET:.0f}-min target"),
              ("walkaway_rate", "Walkaway rate (%)", 100.0, None, None),
              ("daily_cost", "Daily labor cost ($)", 1.0, BUDGET,
               f"\\${BUDGET} budget")]
    fig, axes = plt.subplots(2, 2, figsize=(W, 3.7))
    for ax, (col, label, scale, line, line_label) in zip(axes.flat, panels):
        means = np.array([summaries[n][col].mean() * scale for n in names])
        if col == "daily_cost":
            ax.bar(x, means, color=LIGHT, width=0.62)
            for xi, m in zip(x, means):
                ax.text(xi, m - 14, f"\\${m:.0f}", ha="center", va="top")
            ax.set_ylim(0, 560)
        else:
            cis = [ci_95(summaries[n][col] * scale) for n in names]
            err = np.array([[m - lo, hi - m] for m, (lo, hi) in zip(means, cis)]).T
            ax.bar(x, means, color=LIGHT, width=0.62, yerr=err,
                   error_kw=dict(ecolor=DARK, lw=1.0, capsize=3, capthick=1.0))
            ax.set_ylim(0, max(hi for _, hi in cis) * 1.22)
        if line is not None:
            ax.axhline(line, color=DARK, ls="--", lw=1.0)
            at = 0.5 if col == "daily_cost" else 1.5
            ax.text(at, line * 1.02, line_label, ha="center", va="bottom")
        ax.set_xticks(x)
        ax.set_xticklabels([SHORT[n] for n in names])
        ax.set_ylabel(label)
    fig.suptitle("Scenarios A and C meet the 5-minute target "
                 "within the \\$350 budget",
                 x=0.02, ha="left", fontsize=8, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.97), w_pad=1.6, h_pad=1.2)
    _save(fig, "scenario_comparison.png")


def plot_utilization_by_window(summaries):
    """Share of barista time spent serving, by time window and scenario."""
    names = list(summaries)
    cols = [c for c in summaries[names[0]].columns if c.startswith("util_")]
    data = np.array([[summaries[n][c].mean() for c in cols] for n in names])
    labels = []
    for c in cols:
        start, end = (int(v) for v in c.split("_")[1:])
        labels.append(f"{_clock(start)} to {_clock(end)}")

    fig, ax = plt.subplots(figsize=(W, 2.15))
    ax.imshow(data, cmap="Greys", vmin=0, vmax=1.15, aspect="auto")
    for i in range(len(names)):
        for j in range(len(cols)):
            ax.text(j, i, f"{data[i, j]:.0%}", ha="center", va="center",
                    color="white" if data[i, j] > 0.55 else DARK)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(labels)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names)
    ax.tick_params(length=0)
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(cols)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(names)), minor=True)
    ax.grid(which="minor", color="white", lw=1.5)
    ax.tick_params(which="minor", length=0)
    fig.suptitle(f"With two baristas, the morning rush runs at "
                 f"{data[0, 0]:.0%} utilization",
                 x=0.02, ha="left", fontsize=8, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    _save(fig, "utilization_heatmap.png")
    return dict(zip(names, np.round(data, 3).tolist()))


PLOTS = ("queue_over_time.png", "wait_histograms.png",
         "scenario_comparison.png", "utilization_heatmap.png")


def verify():
    from PIL import Image
    print(f"\nchecking against O'Reilly limits "
          f"({MAX_W_IN} x {MAX_H_IN} in, >= {MIN_DPI} dpi):")
    ok = True
    for name in PLOTS:
        im = Image.open(os.path.join(OUT, name))
        dpi = im.info.get("dpi", (0, 0))[0]
        w, h = (im.width / dpi, im.height / dpi) if dpi else (0, 0)
        bad = []
        if not dpi or dpi < MIN_DPI:
            bad.append("dpi")
        if w > MAX_W_IN + 0.01:
            bad.append("width")
        if h > MAX_H_IN + 0.01:
            bad.append("height")
        ok = ok and not bad
        print(f"  {name:26} {str(im.size):>12} {w:5.2f} x {h:<5.2f} in "
              f"{round(dpi):>4} dpi  {'FAIL: ' + ','.join(bad) if bad else 'ok'}")
    return ok


def main():
    os.makedirs(OUT, exist_ok=True)
    summaries, customers, traces = simulate()
    peaks = plot_queue_over_time(traces)
    plot_wait_histograms(customers, summaries)
    plot_scenario_comparison(summaries)
    util = plot_utilization_by_window(summaries)
    print("\nrush-hour peak line length, replication 0:", peaks)
    print("utilization by window:", util)
    sys.exit(0 if verify() else 1)


if __name__ == "__main__":
    main()
