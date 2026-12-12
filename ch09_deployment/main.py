"""Monte Carlo project duration simulation, packaged as a Cloud Run function.

The model sums lognormal task durations across many iterations and reports
the distribution of total project duration, including the probability of
missing a deadline.

Deployed as an HTTP-triggered Cloud Run function. See README.md.
"""
import json
import math
import os
import secrets
import uuid

import functions_framework
import numpy as np

# Default parameters. In a production architecture these would be read from
# the input layer -- a parameter store or object storage -- rather than
# hard-coded here.
DEFAULT_TASKS = [
    {"name": "requirements", "median_days": 10.0, "log_sigma": 0.25},
    {"name": "design", "median_days": 15.0, "log_sigma": 0.35},
    {"name": "build", "median_days": 40.0, "log_sigma": 0.45},
    {"name": "test", "median_days": 20.0, "log_sigma": 0.40},
    {"name": "deploy", "median_days": 5.0, "log_sigma": 0.30},
]
DEFAULT_ITERATIONS = 100_000
DEFAULT_DEADLINE_DAYS = 110.0

# Cap iterations so a single request cannot exhaust the function's memory
# or exceed its timeout.
MAX_ITERATIONS = 2_000_000


def simulate(tasks, iterations, deadline_days, seed=None):
    """Run the Monte Carlo simulation and return summary statistics.

    Each task duration is lognormal: median_days is the median of the
    distribution and log_sigma is the standard deviation of the underlying
    normal. Task durations are drawn independently and summed.
    """
    rng = np.random.default_rng(seed)
    totals = np.zeros(iterations)

    for task in tasks:
        mu = np.log(task["median_days"])
        totals += rng.lognormal(mean=mu, sigma=task["log_sigma"],
                                size=iterations)

    p50, p80, p90, p95 = np.percentile(totals, [50, 80, 90, 95])
    return {
        "iterations": iterations,
        "deadline_days": deadline_days,
        "mean_days": round(float(totals.mean()), 2),
        "std_days": round(float(totals.std(ddof=1)), 2),
        "p50_days": round(float(p50), 2),
        "p80_days": round(float(p80), 2),
        "p90_days": round(float(p90), 2),
        "p95_days": round(float(p95), 2),
        "prob_over_deadline": round(float((totals > deadline_days).mean()), 4),
        "seed": seed,
    }


def parse_request(payload):
    """Validate the request body and fill in defaults."""
    if not isinstance(payload, dict):
        raise ValueError("request body must be a JSON object")
    tasks = payload.get("tasks", DEFAULT_TASKS)
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("tasks must be a non-empty list")
    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError(f"each task must be a JSON object: {task}")
        for field in ("median_days", "log_sigma"):
            value = task.get(field, 0)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{field} must be positive and finite: {task}")

    iterations = payload.get("iterations", DEFAULT_ITERATIONS)
    if isinstance(iterations, bool) or not isinstance(iterations, int):
        raise ValueError("iterations must be a whole number")
    # At least two iterations, so the sample standard deviation is defined.
    if not 2 <= iterations <= MAX_ITERATIONS:
        raise ValueError(f"iterations must be between 2 and {MAX_ITERATIONS:,}")

    deadline_days = float(payload.get("deadline_days", DEFAULT_DEADLINE_DAYS))
    if not math.isfinite(deadline_days):
        raise ValueError("deadline_days must be finite")
    seed = payload.get("seed")
    if seed is not None and int(seed) < 0:
        raise ValueError("seed must not be negative")
    return tasks, iterations, deadline_days, None if seed is None else int(seed)


@functions_framework.http
def run_simulation(request):
    """HTTP entry point. Accepts an optional JSON body of parameters."""
    raw = request.get_data()
    try:
        payload = json.loads(raw) if raw else {}
        tasks, iterations, deadline, seed = parse_request(payload)
    except (ValueError, TypeError, OverflowError) as exc:
        # Structured logs go to the monitoring layer, where they can be
        # queried and alerted on.
        print(json.dumps({"severity": "ERROR", "message": str(exc)}))
        return ({"error": str(exc)}, 400, {"Content-Type": "application/json"})

    # A request without a seed gets a random one. simulate() returns the seed
    # with the results, so any run can be repeated.
    if seed is None:
        seed = secrets.randbits(48)

    results = simulate(tasks, iterations, deadline, seed)
    results["run_id"] = str(uuid.uuid4())
    results["code_revision"] = os.environ.get("K_REVISION", "local")

    print(json.dumps({"severity": "INFO", "message": "simulation complete",
                      **results}))
    return (results, 200, {"Content-Type": "application/json"})
