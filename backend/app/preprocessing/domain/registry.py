from app.preprocessing.domain.dictionaries.hr import (
    HR_DOMAIN_KNOWLEDGE,
)
from app.preprocessing.domain.models import DomainKnowledge


DOMAIN_KNOWLEDGE: dict[str, DomainKnowledge] = {
    "hr": HR_DOMAIN_KNOWLEDGE,
}


def normalize_domain(domain: str | None) -> str | None:
    if domain is None:
        return None

    normalized_domain = domain.strip().lower()

    return normalized_domain or None


def get_domain_knowledge(
    domain: str | None,
) -> DomainKnowledge | None:
    normalized_domain = normalize_domain(domain)

    if normalized_domain is None:
        return None

    return DOMAIN_KNOWLEDGE.get(normalized_domain)