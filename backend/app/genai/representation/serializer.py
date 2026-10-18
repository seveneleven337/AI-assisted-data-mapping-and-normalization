from app.genai.representation.models import (
    AIColumnRepresentation,
    AIRepresentation,
)
from app.preprocessing.domain.models import DomainKnowledge
from app.preprocessing.representation.models import (
    TableRepresentation,
)


class AIRepresentationSerializer:
    def serialize(
        self,
        table: TableRepresentation,
        domain: str | None = None,
        domain_knowledge: DomainKnowledge | None = None,
        user_context: str | None = None,
    ) -> AIRepresentation:
        columns = [
            AIColumnRepresentation(
                name=column.name,
                position=column.position,
                dtype=column.dtype,
                null_ratio=column.null_ratio,
                unique_ratio=column.unique_ratio,
                sample_values=list(column.sample_values),
                detected_patterns=list(
                    column.detected_patterns
                ),
                numeric_stats=(
                    dict(column.numeric_stats)
                    if column.numeric_stats is not None
                    else None
                ),
                string_stats=(
                    dict(column.string_stats)
                    if column.string_stats is not None
                    else None
                ),
            )
            for column in table.columns
        ]

        serialized_domain_knowledge = []

        if domain_knowledge is not None:
            serialized_domain_knowledge = [
                {
                    "name": concept.name,
                    "description": concept.description,
                    "aliases": list(concept.aliases),
                }
                for concept in domain_knowledge.concepts
            ]

        if user_context is not None:
            user_context = user_context.strip() or None

        return AIRepresentation(
            table={
                "row_count": table.row_count,
                "column_count": table.column_count,
            },
            columns=columns,
            # A domain without a dictionary is still useful context.
            domain=(
                domain_knowledge.domain
                if domain_knowledge is not None
                else domain
            ),
            domain_knowledge=serialized_domain_knowledge,
            user_context=user_context,
        )