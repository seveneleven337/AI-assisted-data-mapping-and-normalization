# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

# from collections import Counter

# from app.models.evaluation import Mapping, ProposedSchema, SchemaConsistency, SchemaIssue


# def calculate_schema_consistency(mappings: list[Mapping], schema: ProposedSchema) -> SchemaConsistency:
#     fields = schema.fields
#     name_counts = Counter(f.name for f in fields)
#     sources_by_name: dict[str, set[str]] = {}
#     for f in fields:
#         sources_by_name.setdefault(f.name, set()).update(f.sources)

#     pairs = {(m.source, m.target) for m in mappings}
#     targeted = {m.target for m in mappings}
#     issues: list[SchemaIssue] = []

#     for name, n in name_counts.items():
#         if n > 1:
#             issues.append(SchemaIssue(type="duplicate_field_name", detail=f"'{name}' is proposed {n} times"))

#     consistent_mappings = 0
#     for m in mappings:
#         if m.target not in sources_by_name:
#             issues.append(SchemaIssue(
#                 type="unknown_target",
#                 detail=f"Mapping {m.source} -> {m.target}: '{m.target}' is not in the proposed schema"))
#         elif m.source not in sources_by_name[m.target]:
#             issues.append(SchemaIssue(
#                 type="source_not_listed",
#                 detail=f"Mapping {m.source} -> {m.target}: '{m.source}' is not in the sources of '{m.target}'"))
#         else:
#             consistent_mappings += 1

#     consistent_fields = 0
#     for f in fields:
#         ok = name_counts[f.name] == 1
#         if f.name not in targeted:
#             issues.append(SchemaIssue(type="unused_field", detail=f"No mapping targets '{f.name}'"))
#             ok = False
#         for s in f.sources:
#             if (s, f.name) not in pairs:
#                 issues.append(SchemaIssue(
#                     type="source_not_mapped",
#                     detail=f"'{f.name}' lists source '{s}', but no mapping {s} -> {f.name} exists"))
#                 ok = False
#         consistent_fields += ok

#     total = len(mappings) + len(fields)
#     return SchemaConsistency(
#         score=(consistent_mappings + consistent_fields) / total if total else None,
#         is_consistent=not issues,
#         issues=issues,
#     )