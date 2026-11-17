import pytest

from app.models.evaluation import BackendDomain
from app.services.domain import domain_knowledge_used


@pytest.mark.parametrize("domain,expected", [
    (None, None),
    (BackendDomain(), None),
    (BackendDomain(sent=False), False),
    (BackendDomain(sent=False, has_knowledge=True), False),
    (BackendDomain(sent=True, has_knowledge=True), True),
    (BackendDomain(sent=True, has_knowledge=False), False),
    (BackendDomain(sent=True), True),
])
def test_domain_knowledge_used(domain, expected):
    assert domain_knowledge_used(domain) is expected