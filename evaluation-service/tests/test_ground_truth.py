from app.services.common import build_truth
from app.services.ground_truth import load_ground_truth


def test_synonyms_are_loaded():
    truth = build_truth(load_ground_truth())
    assert len(truth) == 7
    assert truth["Role"] == {"job_title", "role"}
    assert truth["Employee_ID"] == {"employee_id"}