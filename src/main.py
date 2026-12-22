"""Sample Databricks job entry point."""

import argparse


def parse_args() -> argparse.Namespace:
    """Parse the Databricks job arguments.

    Returns:
        argparse.Namespace: Parsed job arguments.

    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True)
    return parser.parse_args()


def main() -> None:
    """Print the configured catalog and sample message.

    Returns:
        None.

    """
    args = parse_args()
    print(f"databricks-car-rag bundle is running with catalog {args.catalog}")


if __name__ == "__main__":
    main()
