from app.preprocessing.domain.dictionaries.hr import (
    HR_DOMAIN_KNOWLEDGE,
)
from app.preprocessing.domain.registry import (
    get_domain_knowledge,
    normalize_domain,
)


def test_hr_domain_knowledge() -> None:
    assert HR_DOMAIN_KNOWLEDGE.domain == "hr"

    assert (
        HR_DOMAIN_KNOWLEDGE.description
        == "Human resources and employee-related organizational data."
    )

    assert len(HR_DOMAIN_KNOWLEDGE.concepts) > 0


def test_hr_contains_employee_concept() -> None:
    employee = next(
        concept
        for concept in HR_DOMAIN_KNOWLEDGE.concepts
        if concept.name == "employee"
    )

    assert employee.description == (
        "A person employed by an organization."
    )

    assert "employee_id" in employee.aliases


def test_hr_contains_salary_concept() -> None:
    salary = next(
        concept
        for concept in HR_DOMAIN_KNOWLEDGE.concepts
        if concept.name == "salary"
    )

    assert salary.description == (
        "Compensation associated with an employee."
    )

    assert "annual_salary" in salary.aliases


def test_hr_contains_employment_dates() -> None:
    concept_names = {
        concept.name
        for concept in HR_DOMAIN_KNOWLEDGE.concepts
    }

    assert "hire_date" in concept_names
    assert "termination_date" in concept_names


def test_normalize_domain() -> None:
    assert normalize_domain(" Finance ") == "finance"
    assert normalize_domain("   ") is None
    assert normalize_domain(None) is None


def test_get_domain_knowledge() -> None:
    assert get_domain_knowledge(" HR ") is HR_DOMAIN_KNOWLEDGE
    assert get_domain_knowledge("finance") is None
    assert get_domain_knowledge(None) is None