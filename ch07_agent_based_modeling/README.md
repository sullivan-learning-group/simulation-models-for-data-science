# Chapter 7: Agent-based modeling

Companion files for Chapter 7 and Appendix D. Install the dependencies from the top of the repository first (see the main README). The scripts need Mesa 3.1 or later, below Mesa 4.

## What to run

Run the scripts from this folder.

1. `python mesa_minimal_abm.py` runs the minimal Mesa example from the chapter's first listing.
2. `python run_experiments.py` runs the coffee shop market experiments: the baseline and the three strategy scenarios (quality positioning, competitive pricing, and differentiation), followed by convergence, sensitivity, scale, a travel-distance probe, and the delayed-entry variant in which the owner opens 120 days after the competitors. It writes its results as CSV and NPZ files to `results/`.
3. `python conformance_checks.py` runs the submodel traces and specification conformance checks from Template C, Sections 1 and 2, and prints them to the console.

`coffee_shop_abm.py` is the model itself. It defines the agents, the model, the parameters, and the scenarios, and the other two scripts import it. Running it on its own produces no output.

## Specifications

- `Template_A_ABM.md`, `Template_B_ABM.md`, and `Template_C_ABM.md` are the blank templates.
- The `_coffee_shop` versions are the completed specifications for the book's example.
