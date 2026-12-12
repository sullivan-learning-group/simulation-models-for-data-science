# Monte Carlo Project Duration Simulation

A small simulation packaged three ways from the same `main.py`: as a local
script, as a Google Cloud Run function, and as a Docker container.

The model draws a lognormal duration for each project task, sums them, and
repeats for many iterations. It reports the mean, the P50/P80/P90/P95
percentiles, and the probability of finishing after a deadline.

## Files

| File | Purpose |
| --- | --- |
| `main.py` | The simulation and the HTTP entry point `run_simulation` |
| `run_local.py` | Runs the model directly, no server or cloud account needed |
| `requirements.txt` | `functions-framework` and `numpy` |
| `Dockerfile` | Builds a container that serves the same entry point |
| `alert_false_alarm_rate.py` | Measures how often repeated checks raise a false alarm |

## Run it locally

```bash
pip install -r requirements.txt
python run_local.py --iterations 200000 --deadline 110 --seed 42
```

To exercise the HTTP entry point exactly as the cloud runtime will:

```bash
functions-framework --target=run_simulation --port=8080
curl -X POST localhost:8080 \
  -H "Content-Type: application/json" \
  -d '{"iterations": 100000, "deadline_days": 110, "seed": 42}'
```

## Deploy as a Cloud Run function

```bash
gcloud functions deploy monte-carlo-duration \
  --gen2 \
  --runtime=python312 \
  --region=us-central1 \
  --source=. \
  --entry-point=run_simulation \
  --trigger-http \
  --memory=512Mi \
  --timeout=120s \
  --no-allow-unauthenticated
```

The function requires authentication. Invoke it with an identity token:

```bash
URL=$(gcloud functions describe monte-carlo-duration --gen2 \
      --region=us-central1 --format='value(serviceConfig.uri)')

curl -X POST "$URL" \
  -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  -H "Content-Type: application/json" \
  -d '{"iterations": 500000, "deadline_days": 110}'
```

## Run it in a container

The `Dockerfile` installs the same Functions Framework the cloud runtime uses,
so `main.py` needs no changes.

```bash
docker build -t monte-carlo-sim .
docker run --rm -p 8080:8080 monte-carlo-sim

curl -X POST localhost:8080 \
  -H "Content-Type: application/json" \
  -d '{"iterations": 200000, "seed": 42}'
```

Run the model as a batch job instead of a service, overriding the entry point:

```bash
docker run --rm monte-carlo-sim python run_local.py --iterations 500000 --seed 42
```

Deploy to Cloud Run, which builds the image from the Dockerfile in this
directory:

```bash
gcloud run deploy monte-carlo-sim \
  --source=. \
  --region=us-central1 \
  --memory=512Mi \
  --no-allow-unauthenticated
```

## Request and response

Every field in the request body is optional; omitted fields fall back to the
defaults in `main.py`.

```json
{
  "tasks": [
    {"name": "build", "median_days": 40.0, "log_sigma": 0.45}
  ],
  "iterations": 100000,
  "deadline_days": 110.0,
  "seed": 42
}
```

```json
{
  "iterations": 100000,
  "deadline_days": 110.0,
  "mean_days": 97.37,
  "std_days": 23.73,
  "p50_days": 93.72,
  "p80_days": 114.52,
  "p90_days": 128.04,
  "p95_days": 141.06,
  "prob_over_deadline": 0.2492,
  "seed": 42,
  "run_id": "29845008-93da-46e7-93d2-6af5fd30ebdd",
  "code_revision": "local"
}
```

`median_days` is the median of the lognormal distribution and `log_sigma` is
the standard deviation of the underlying normal — larger values mean a longer
right tail. Passing a `seed` makes a run reproducible; omitting it draws a
fresh sample each time and returns the seed it used, so you can repeat the run.

## Notes on serverless simulation

- **Iterations are capped** at 2,000,000 per request. A serverless function has
  a hard timeout, so the cap keeps a single request from running past it.
- **Scale out, not up.** Rather than one request with 50 million iterations,
  invoke the function many times, each with its own seed, and pool the results.
  Generate the seeds with NumPy's `SeedSequence` instead of numbering them 1, 2, 3.
  Independent iterations are what make Monte Carlo work well on serverless
  infrastructure.
- **Log lines are JSON** with a `severity` field, which Cloud Logging parses
  into structured entries you can query and alert on.
- **Parameters are hard-coded here** for the sake of a self-contained example.
  In the reference architecture they come from the input layer — a parameter
  store or object storage — so runs are reproducible from stored inputs.
