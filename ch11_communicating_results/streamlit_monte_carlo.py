"""
Simple Streamlit Monte Carlo Dashboard
---------------------------------------
Run with:  streamlit run streamlit_monte_carlo.py
Requires:  pip install streamlit numpy matplotlib
"""

import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

st.title("Monte Carlo: Project Cost Estimator")
st.markdown(
    "Adjust the sliders to see how input uncertainty affects the "
    "total project cost distribution."
)

# --- Sidebar controls (sliders + dropdown) ---
st.sidebar.header("Simulation Parameters")

n_simulations = st.sidebar.slider(
    "Number of simulations", 500, 20_000, 5_000, step=500
)

labor_mean = st.sidebar.slider(
    "Avg labor cost ($K)", 100, 500, 250
)
labor_std = st.sidebar.slider(
    "Labor uncertainty ($K)", 10, 100, 40
)

materials_mean = st.sidebar.slider(
    "Avg materials cost ($K)", 50, 300, 120
)
materials_std = st.sidebar.slider(
    "Materials uncertainty ($K)", 5, 80, 25
)

risk_event = st.sidebar.selectbox(
    "Risk scenario",
    ["None", "Supply-chain delay (+15%)", "Regulatory change (+25%)"]
)

# --- Run simulation ---
rng = np.random.default_rng(42)

labor = rng.normal(labor_mean, labor_std, n_simulations)
materials = rng.normal(materials_mean, materials_std, n_simulations)
total_cost = labor + materials

# Apply risk scenario
if risk_event == "Supply-chain delay (+15%)":
    total_cost *= 1.15
elif risk_event == "Regulatory change (+25%)":
    total_cost *= 1.25

# --- Summary metrics ---
col1, col2, col3 = st.columns(3)
col1.metric("Mean cost", f"${total_cost.mean():,.0f}K")
col2.metric("5th percentile", f"${np.percentile(total_cost, 5):,.0f}K")
col3.metric("95th percentile", f"${np.percentile(total_cost, 95):,.0f}K")

# --- Histogram with annotated threshold ---
budget_threshold = st.slider(
    "Budget threshold ($K)", 200, 800, 400
)

# A small figure with large type keeps the chart legible at any page width,
# including the printed book.
plt.rcParams.update({"font.size": 13})
fig, ax = plt.subplots(figsize=(4, 2.6))
counts, _, _ = ax.hist(total_cost, bins=60, color="#4A90D9", edgecolor="white", alpha=0.85)
ax.set_ylim(0, counts.max() * 1.5)  # headroom for the label
ax.axvline(budget_threshold, color="#D94A4A", linewidth=2, linestyle="--")

# Shade the over-budget region
over_budget_pct = (total_cost > budget_threshold).mean() * 100
if budget_threshold < total_cost.max():
    ax.axvspan(budget_threshold, total_cost.max(), ymax=0.9,
               color="#D94A4A", alpha=0.12)

ax.set_xlabel("Total Project Cost ($K)")
ax.set_ylabel("Frequency")
ax.set_title("Simulated Cost Distribution")
# Label the budget line on whichever side has more room.
x_left, x_right = ax.get_xlim()
label_right = x_right - budget_threshold > budget_threshold - x_left
ax.text(
    budget_threshold + (8 if label_right else -8),
    ax.get_ylim()[1] * 0.95,
    f"Budget: ${budget_threshold}K\n{over_budget_pct:.1f}% over budget",
    ha="left" if label_right else "right",
    va="top", color="#D94A4A", fontsize=12, fontweight="bold"
)

st.pyplot(fig)

st.caption(
    f"Based on {n_simulations:,} simulations. "
    f"There is a {over_budget_pct:.1f}% probability of exceeding "
    f"the ${budget_threshold}K budget threshold."
)
