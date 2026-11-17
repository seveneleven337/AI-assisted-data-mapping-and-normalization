from app.models.evaluation import BackendDomain


def domain_knowledge_used(domain: BackendDomain | None) -> bool | None:
    """True/False when the backend says; None when the response has no usable domain info."""
    if domain is None or domain.sent is None:
        return None
    if not domain.sent:
        return False
    return domain.has_knowledge is not False