# Minimal MLOps Batch Job

This repository contains a small deterministic Python batch job for an ML/MLOps technical assessment. The job reads OHLCV data from `data.csv`, loads runtime settings from `config.yaml`, computes a rolling mean over the `close` column, generates a binary signal, and writes machine-readable metrics plus detailed logs.

The implementation is designed for:

- Reproducible execution through a YAML config and fixed random seed
- Observability through `metrics.json` and `run.log`
- Deployment readiness through a Dockerized one-command run

## Repository Contents

- `run.py` - CLI entry point for the batch job
- `config.yaml` - job configuration with `seed`, `window`, and `version`
- `data.csv` - input OHLCV dataset
- `requirements.txt` - Python dependencies
- `Dockerfile` - container definition for the batch job
- `metrics.json` - sample successful metrics output
- `run.log` - sample successful log output

## Processing Logic

The job performs the following steps:

1. Loads and validates `config.yaml`.
2. Sets the random seed from config for deterministic runs.
3. Loads and validates the CSV input.
4. Confirms the input is readable, non-empty, and contains a `close` column.
5. Computes a rolling mean over `close` using the configured `window`.
6. Generates `signal = 1` when `close > rolling_mean`; otherwise `signal = 0`.
7. Drops the first `window - 1` rows where the rolling mean is unavailable.
8. Writes `metrics.json` in both success and error cases.
9. Writes detailed execution logs to `run.log`.

With the provided config, `window: 5`, so the first 4 rows are excluded from the final signal metrics.

## Local Run

Create and activate a virtual environment:

```bash
python -m venv env
source env/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the batch job:

```bash
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
```

On success, the job writes `metrics.json`, writes `run.log`, prints the final metrics JSON to stdout, and exits with code `0`.

## Docker Run

Build the image:

```bash
docker build -t mlops-task .
```

Run the container:

```bash
docker run --rm mlops-task
```

The container includes `data.csv` and `config.yaml`, runs the same CLI command, writes `metrics.json` and `run.log` inside the container, prints the final metrics JSON to stdout, and exits with code `0` on success.

## Configuration

Current `config.yaml`:

```yaml
seed: 42
window: 5
version: "v1"
```

Required config fields:

- `seed` - integer seed for reproducibility
- `window` - rolling mean window size
- `version` - output version string

## Example Metrics

Sample successful `metrics.json`:

```json
{
    "version": "v1",
    "rows_processed": 9996,
    "metric": "signal_rate",
    "value": 0.4991,
    "latency_ms": 21,
    "seed": 42,
    "status": "success"
}
```

`latency_ms` may vary slightly by machine and runtime environment.

## Error Handling

If validation or processing fails, the job still writes a metrics file with this structure:

```json
{
    "version": "v1",
    "status": "error",
    "error_message": "Description of what went wrong"
}
```

Handled error cases include missing input files, invalid or empty CSV files, missing `close` column, and invalid config structure.
