from dataclasses import asdict
import json

from app.genai.representation.models import AIRepresentation


class PromptBuilder:
    SYSTEM_PROMPT = """
You are an AI data normalization assistant.

Your task is to analyze a source table representation, first propose
a normalized schema for it, and then map each source column to a field
of that proposed schema.

You must use all available evidence:
- source column names
- data types
- null ratios
- uniqueness ratios
- sample values
- detected patterns
- domain information
- domain knowledge
- user context

Important rules:

1. Propose a normalized schema based on the source data.
2. Create a mapping for each source column.
3. The mapping target must exist in the proposed schema.
4. Do not invent information that is not supported by the input.
5. Domain knowledge is contextual evidence, not absolute truth.
6. Use detected patterns as evidence when relevant.
7. Confidence must represent the system's confidence in the mapping.
8. Give a concise reason explaining the mapping.
9. Do not modify the source dataset.
10. Do not generate transformed rows.
11. Do not generate an Excel file.
12. Do not transform values yourself. Choose a dtype and a text_case
    for each field; the system uses them to normalize every value.
13. User context, when given, is information from the user about the
    fields. Use it as evidence together with the observed data.

The output must strictly follow the provided response schema.
""".strip()

    def build(self, representation: AIRepresentation) -> str:
        representation_data = asdict(representation)

        serialized_representation = json.dumps(
            representation_data,
            indent=2,
            ensure_ascii=False,
        )

        return (
            f"{self.SYSTEM_PROMPT}\n\n"
            "Source table representation:\n"
            "```json\n"
            f"{serialized_representation}\n"
            "```"
        )