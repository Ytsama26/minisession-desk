"""Copy a validated snapshot to a NEW private backup file. Never overwrite data."""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_integrity import validate_data


def backup(source, destination):
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes()  # Atomic application writes mean old or new, never a partial file.
    validate_data(json.loads(raw))
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("destination")
    args = parser.parse_args()
    try:
        backup(args.source, args.destination)
    except (OSError, ValueError, TypeError, KeyError) as problem:
        parser.exit(1, f"Backup not completed: {problem}\n")
    print("Validated backup created. Keep it private and outside the repository.")
