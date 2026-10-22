from app.models.evaluation import Mapping


def find_unmapped_sources(mappings: list[Mapping], truth: dict[str, set[str]]) -> list[str]:
    mapped = {m.source for m in mappings}
    return [source for source in truth if source not in mapped]