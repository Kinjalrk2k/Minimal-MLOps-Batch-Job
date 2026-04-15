import argparse
import yaml
import pandas as pd
import numpy as np
import json
import logging
import time
import sys


def setup_logger(log_file):
    """
    Configure the logging system.

    Logs are written to the specified file with timestamps,
    log level, and message content.

    Args:
        log_file (str): Path to the log file.
    """
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )


def load_config(path):
    """
    Load and validate YAML configuration file.

    Ensures required fields exist:
    - seed (int): for reproducibility
    - window (int): rolling window size
    - version (str): version identifier

    Args:
        path (str): Path to YAML config file

    Returns:
        dict: Parsed configuration dictionary

    Raises:
        ValueError: If required keys are missing
    """
    with open(path, 'r') as f:
        config = yaml.safe_load(f)

    required = ["seed", "window", "version"]
    for key in required:
        if key not in config:
            raise ValueError(f"Missing config key: {key}")

    return config


def load_data(path):
    """
    Load and validate input CSV dataset.

    Validation checks:
    - File is readable
    - Data is not empty
    - Required column 'close' exists

    Args:
        path (str): Path to CSV file

    Returns:
        pandas.DataFrame: Loaded dataset

    Raises:
        ValueError: If dataset is invalid
    """
    df = pd.read_csv(path)

    if df.empty:
        raise ValueError("CSV is empty")

    if "close" not in df.columns:
        raise ValueError("Missing 'close' column")

    return df


def compute_signal(df, window):
    """
    Compute rolling mean and generate binary trading signal.

    Signal logic:
    - signal = 1 if close > rolling_mean
    - signal = 0 otherwise

    Notes:
    - First (window - 1) rows will have NaN rolling mean
    - These rows are dropped to maintain consistency

    Args:
        df (pandas.DataFrame): Input dataset
        window (int): Rolling window size

    Returns:
        pandas.DataFrame: DataFrame with rolling_mean and signal columns
    """
    df["rolling_mean"] = df["close"].rolling(window=window).mean()
    df["signal"] = (df["close"] > df["rolling_mean"]).astype(int)

    # Drop rows where rolling mean is NaN (initial rows)
    df = df.dropna()

    return df


def main(args):
    """
    Main execution function for the batch job.

    Workflow:
    1. Initialize logging
    2. Load and validate config
    3. Set random seed (reproducibility)
    4. Load and validate dataset
    5. Compute rolling mean and signals
    6. Calculate metrics
    7. Save metrics JSON and logs

    Handles both success and failure cases, ensuring metrics
    are always written.

    Args:
        args: Parsed CLI arguments
    """
    start_time = time.time()

    try:
        setup_logger(args.log_file)
        logging.info("Job started")

        # Load config
        config = load_config(args.config)
        logging.info(f"Config loaded: {config}")

        # Set seed for deterministic behavior
        np.random.seed(config["seed"])

        # Load dataset
        df = load_data(args.input)
        logging.info(f"Rows loaded: {len(df)}")

        # Compute rolling mean and signal
        df = compute_signal(df, config["window"])
        logging.info("Computed rolling mean and signals")

        # Metrics computation
        rows_processed = len(df)
        signal_rate = df["signal"].mean()

        latency_ms = int((time.time() - start_time) * 1000)

        metrics = {
            "version": config["version"],
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": round(float(signal_rate), 4),
            "latency_ms": latency_ms,
            "seed": config["seed"],
            "status": "success"
        }

        logging.info(f"Metrics: {metrics}")
        logging.info("Job completed successfully")

        # Write metrics to output file
        with open(args.output, "w") as f:
            json.dump(metrics, f, indent=4)

        # Print metrics (required for Docker stdout)
        print(json.dumps(metrics, indent=4))

        sys.exit(0)

    except Exception as e:
        # Handle errors and ensure metrics file is written
        error_metrics = {
            "version": "v1",
            "status": "error",
            "error_message": str(e)
        }

        logging.exception("Error occurred")

        with open(args.output, "w") as f:
            json.dump(error_metrics, f, indent=4)

        print(json.dumps(error_metrics, indent=4))

        sys.exit(1)


if __name__ == "__main__":
    """
    CLI entry point.

    Expected usage:
    python run.py --input data.csv --config config.yaml \
                  --output metrics.json --log-file run.log
    """
    parser = argparse.ArgumentParser()

    parser.add_argument("--input", required=True, help="Path to input CSV file")
    parser.add_argument("--config", required=True, help="Path to YAML config file")
    parser.add_argument("--output", required=True, help="Path to output metrics JSON")
    parser.add_argument("--log-file", required=True, help="Path to log file")

    args = parser.parse_args()
    main(args)