CONFIDENCE_THRESHOLD = 0.95  # >= auto-accept, < human review
SOURCE_OVERLAP_THRESHOLD = 0.5   # warn when less than this share of sources lines up

SUCCESS_TIERS = [
    {
        "name": "minimum",
        "description": "AI shows potential and can reduce manual work, but significant human involvement is still required.",
        "criteria": {
            "mapping_accuracy": (">=", 0.80),
            "coverage": (">=", 0.85),
            "high_confidence_accuracy": (">=", 0.90),
            "human_review_rate": ("<=", 0.30),
        },
    },
    {
        "name": "target",
        "description": "AI is useful as a productivity tool and can automate most straightforward mappings.",
        "criteria": {
            "mapping_accuracy": (">=", 0.85),
            "coverage": (">=", 0.90),
            "high_confidence_accuracy": (">=", 0.95),
            "human_review_rate": ("<=", 0.20),
        },
    },
    {
        "name": "excellent",
        "description": "Very promising result and strong candidate for further development.",
        "criteria": {
            "mapping_accuracy": (">=", 0.90),
            "coverage": (">=", 0.95),
            "high_confidence_accuracy": (">=", 0.98),
            "human_review_rate": ("<=", 0.10),
        },
    },
]