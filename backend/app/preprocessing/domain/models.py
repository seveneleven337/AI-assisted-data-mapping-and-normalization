from dataclasses import dataclass, field


@dataclass(frozen=True)
class DomainConcept:
    name: str
    description: str
    aliases: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DomainKnowledge:
    domain: str
    description: str
    concepts: list[DomainConcept] = field(default_factory=list)