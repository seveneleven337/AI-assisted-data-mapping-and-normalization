# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

# from app.models.evaluation import (
#     FieldResult, ProposedField, ProposedSchema, SchemaProposalAccuracy,
# )


# def accepted_names(field: ProposedField, truth: dict[str, set[str]]) -> set[str] | None:
#     """Names accepted for ALL of the field's sources; None if a source is missing or unknown."""
#     if not field.sources or any(s not in truth for s in field.sources):
#         return None
#     return set.intersection(*(truth[s] for s in field.sources))


# def calculate_schema_proposal_accuracy(
#     schema: ProposedSchema, truth: dict[str, set[str]]
# ) -> SchemaProposalAccuracy:
#     results = []
#     for f in schema.fields:
#         accepted = accepted_names(f, truth)
#         results.append(
#             FieldResult(
#                 name=f.name,
#                 sources=f.sources,
#                 expected=sorted(accepted) if accepted is not None else None,
#                 correct=accepted is not None and f.name in accepted,
#                 known_concept=accepted is not None,
#                 description=f.description,
#             )
#         )

#     total = len(results)
#     covered = {s for f in schema.fields for s in f.sources} & set(truth)
#     return SchemaProposalAccuracy(
#         name_accuracy=sum(r.correct for r in results) / total if total else None,
#         concept_recall=len(covered) / len(truth) if truth else None,
#         concept_precision=sum(r.known_concept for r in results) / total if total else None,
#         field_results=results,
#         missed_concepts=[s for s in truth if s not in covered],   # benchmark order
#         extra_fields=[r.name for r in results if not r.known_concept],
#     )