# Runs the same simulation function inside a container.
#
# The Functions Framework is the same library Cloud Run functions uses to wrap an
# entry point in an HTTP server, so main.py needs no changes to run here. The
# resulting image runs locally under Docker, on Cloud Run, or on any container
# platform, including a Kubernetes cluster.

FROM python:3.12-slim

# Do not buffer stdout, so log lines reach the monitoring layer immediately.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install dependencies first so this layer is cached across code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py run_local.py ./

# Run as a non-root user.
RUN useradd --create-home --uid 1000 simuser && chown -R simuser:simuser /app
USER simuser

# Cloud Run and other platforms inject PORT; default to 8080 for local runs.
ENV PORT=8080
EXPOSE 8080

CMD exec functions-framework --target=run_simulation --host=0.0.0.0 --port=$PORT
