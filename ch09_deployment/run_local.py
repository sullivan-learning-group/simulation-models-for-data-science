"""Run the simulation locally, without the Cloud Run functions runtime.

    python run_local.py
    python run_local.py --iterations 500000 --deadline 120 --seed 42
"""
import argparse
import json

from main import DEFAULT_TASKS, simulate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=100_000)
    parser.add_argument("--deadline", type=float, default=110.0)
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    results = simulate(DEFAULT_TASKS, args.iterations, args.deadline, args.seed)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
