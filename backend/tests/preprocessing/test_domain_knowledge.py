from app.preprocessing.domain.dictionaries.hr import (
    HR_DOMAIN_KNOWLEDGE,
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