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

VALUE_SUCCESS_TIERS = [
    {
        "name": "minimum",
        "description": "Normalization removes much of the formatting noise, but significant manual cleanup remains.",
        "criteria": {
            "mean_column_conformance": (">=", 0.80),
            "fully_conformant_rows": (">=", 0.60),
            "weakest_column_conformance": (">=", 0.50),
            "profiled_column_coverage": (">=", 0.80),
        },
    },
    {
        "name": "target",
        "description": "Most columns follow the expected format and most rows are usable without cleanup.",
        "criteria": {
            "mean_column_conformance": (">=", 0.90),
            "fully_conformant_rows": (">=", 0.75),
            "weakest_column_conformance": (">=", 0.70),
            "profiled_column_coverage": (">=", 0.90),
        },
    },
    {
        "name": "excellent",
        "description": "Output follows the expected formats almost everywhere.",
        "criteria": {
            "mean_column_conformance": (">=", 0.95),
            "fully_conformant_rows": (">=", 0.90),
            "weakest_column_conformance": (">=", 0.85),
            "profiled_column_coverage": (">=", 1.0),
        },
    },
]