"""One path and one loader for the required seed file."""

from pathlib import Path

from core.transforms import load_seed

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "seed.json"


def read_seed():
    return load_seed(str(SEED_PATH))
