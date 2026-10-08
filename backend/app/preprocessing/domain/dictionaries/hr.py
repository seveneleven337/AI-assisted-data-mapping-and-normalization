from app.preprocessing.domain.models import (
    DomainConcept,
    DomainKnowledge,
)


HR_DOMAIN_KNOWLEDGE = DomainKnowledge(
    domain="hr",
    description=(
        "Human resources and employee-related organizational data."
    ),
    concepts=[
        DomainConcept(
            name="employee",
            description="A person employed by an organization.",
            aliases=[
                "employee",
                "worker",
                "staff",
                "person",
                "employee_id",
                "staff_id",
            ],
        ),
        DomainConcept(
            name="employee_email",
            description="Email address associated with an employee.",
            aliases=[
                "email",
                "email_address",
                "employee_email",
                "work_email",
                "business_email",
            ],
        ),
        DomainConcept(
            name="employee_phone",
            description="Phone number associated with an employee.",
            aliases=[
                "phone",
                "phone_number",
                "mobile",
                "mobile_number",
                "telephone",
            ],
        ),
        DomainConcept(
            name="first_name",
            description="An employee's given name.",
            aliases=[
                "first_name",
                "firstname",
                "given_name",
            ],
        ),
        DomainConcept(
            name="last_name",
            description="An employee's family name.",
            aliases=[
                "last_name",
                "lastname",
                "surname",
                "family_name",
            ],
        ),
        DomainConcept(
            name="department",
            description="Organizational department where an employee works.",
            aliases=[
                "department",
                "department_name",
                "dept",
            ],
        ),
        DomainConcept(
            name="job_title",
            description="The position or job title held by an employee.",
            aliases=[
                "job_title",
                "jobtitle",
                "title",
                "position",
                "role",
            ],
        ),
        DomainConcept(
            name="salary",
            description="Compensation associated with an employee.",
            aliases=[
                "salary",
                "annual_salary",
                "monthly_salary",
                "pay",
                "compensation",
                "wage",
            ],
        ),
        DomainConcept(
            name="hire_date",
            description="Date when an employee started employment.",
            aliases=[
                "hire_date",
                "hiring_date",
                "start_date",
                "employment_start",
                "date_joined",
            ],
        ),
        DomainConcept(
            name="termination_date",
            description="Date when an employee's employment ended.",
            aliases=[
                "termination_date",
                "end_date",
                "employment_end",
                "leaving_date",
            ],
        ),
        DomainConcept(
            name="employment_status",
            description="Current employment status of an employee.",
            aliases=[
                "status",
                "employment_status",
                "employee_status",
            ],
        ),
        DomainConcept(
            name="manager",
            description="Person responsible for managing an employee.",
            aliases=[
                "manager",
                "manager_name",
                "supervisor",
                "supervisor_name",
            ],
        ),
    ],
)