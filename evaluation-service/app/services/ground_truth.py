import csv
from pathlib import Path

from app.models.evaluation import GroundTruthItem

GT_DIR = Path(__file__).resolve().parent.parent / "ground_truth"


def load_ground_truth(dataset_id: str) -> list[GroundTruthItem]:
    path = GT_DIR / dataset_id / "mappings.csv"
    if not path.exists():
        raise FileNotFoundError(dataset_id)
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [GroundTruthItem(**row) for row in csv.DictReader(f)]