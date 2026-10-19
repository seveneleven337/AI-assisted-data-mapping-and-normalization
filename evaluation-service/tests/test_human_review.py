from app.services.human_review import calculate_review_rate
from tests.helpers import m


def test_boundary_095_is_auto_accepted():
    assert calculate_review_rate([m("a", "b", 0.95)]) == 0.0


def test_just_below_threshold_needs_review():
    assert calculate_review_rate([m("a", "b", 0.94)]) == 1.0


def test_mixed():
    ms = [m("a", "b", 0.94), m("c", "d", 0.99)]
    assert calculate_review_rate(ms) == 0.5


def test_empty_returns_none():
    assert calculate_review_rate([]) is None