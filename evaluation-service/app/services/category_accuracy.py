from app.models.evaluation import CategoryAccuracy, Mapping
from app.services.common import is_correct


def calculate_category_accuracy(
    mappings: list[Mapping],
    truth: dict[str, set[str]],
    categories: dict[str, str],
) -> dict[str, CategoryAccuracy]:
    # dict.fromkeys keeps the order in which categories first appear in mappings.csv
    counts = {c: [0, 0] for c in dict.fromkeys(categories.values())}  # [correct, total]

    for m in mappings:
        category = categories.get(m.source)
        if category is None:
            continue  # source not in ground truth
        counts[category][1] += 1
        counts[category][0] += is_correct(m, truth)

    return {
        c: CategoryAccuracy(
            accuracy=correct / total if total else None,
            correct=correct,
            total=total,
        )
        for c, (correct, total) in counts.items()
    }