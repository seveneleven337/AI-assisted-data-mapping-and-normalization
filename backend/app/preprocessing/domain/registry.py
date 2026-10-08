from app.preprocessing.domain.dictionaries.hr import (
    HR_DOMAIN_KNOWLEDGE,
)
from app.preprocessing.domain.models import DomainKnowledge


DOMAIN_KNOWLEDGE: dict[str, DomainKnowledge] = {
    "hr": HR_DOMAIN_KNOWLEDGE,
}


def get_domain_knowledge(
    domain: str | None,
) -> DomainKnowledge | None:
    if domain is None:
        return None

    normalized_domain = domain.strip().lower()

    if not normalized_domain:
        return None

    return DOMAIN_KNOWLEDGE.get(normalized_domain)