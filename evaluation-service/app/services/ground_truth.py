import csv
from pathlib import Path

from app.models.evaluation import GroundTruthItem

GT_DIR = Path(__file__).resolve().parent.parent / "ground_truth"
MVP_DATASET = "hr_001"


def load_ground_truth() -> list[GroundTruthItem]:
    path = GT_DIR / MVP_DATASET / "mappings.csv"
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [GroundTruthItem(**row) for row in csv.DictReader(f)]