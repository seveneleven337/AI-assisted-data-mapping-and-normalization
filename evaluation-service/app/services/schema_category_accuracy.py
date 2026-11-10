# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

# from collections import Counter

# from app.models.evaluation import CategorySchemaAccuracy, FieldResult


# def calculate_schema_category_accuracy(
#     results: list[FieldResult],
#     categories: dict[str, str],
# ) -> dict[str, CategorySchemaAccuracy]:
#     order = list(dict.fromkeys(categories.values()))
#     concept_total = Counter(categories.values())

#     covered_sources = {s for r in results for s in r.sources} & set(categories)
#     covered = Counter(categories[s] for s in covered_sources)

#     counts = {c: [0, 0] for c in order}  # [correct, total]
#     for r in results:
#         if not r.known_concept:
#             continue  # invented field: no category
#         cats = {categories[s] for s in r.sources}
#         key = next(iter(cats)) if len(cats) == 1 else "mixed"
#         bucket = counts.setdefault(key, [0, 0])
#         bucket[1] += 1
#         bucket[0] += r.correct

#     return {
#         c: CategorySchemaAccuracy(
#             name_accuracy=correct / total if total else None,
#             correct=correct,
#             total=total,
#             concept_recall=covered[c] / concept_total[c] if concept_total[c] else None,
#             covered=covered[c],
#             concept_total=concept_total[c],
#         )
#         for c, (correct, total) in counts.items()
#     }