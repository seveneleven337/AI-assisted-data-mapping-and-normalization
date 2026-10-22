from app.services.common import build_truth
from app.services.ground_truth import load_ground_truth


def test_synonyms_are_loaded():
    truth = build_truth(load_ground_truth())
    assert list(truth) == [
        "Employee_ID", "Full_Name", "Role", "Department", "Salary", "Join_Date", "Status",
    ]
    assert truth["Employee_ID"] == {"employee_id", "employee_number"}
    assert truth["Full_Name"] == {"full_name", "employee_name"}
    assert truth["Role"] == {"role", "job_title", "job_role", "position"}
    assert truth["Department"] == {"department", "department_name"}
    assert truth["Salary"] == {"salary", "wage", "pay"}
    assert truth["Join_Date"] == {"join_date", "hire_date", "start_date"}
    assert truth["Status"] == {"status", "employment_status"}


def test_categories_are_loaded():
    from app.services.common import build_categories
    cats = build_categories(load_ground_truth())
    assert cats["Role"] == "synonym"
    assert cats["Salary"] == "easy"
    assert set(cats.values()) == {"easy", "synonym"}


def test_ground_truth_file_hygiene():
    # Catches typos like "role | job_title" or a trailing "|"
    for item in load_ground_truth():
        names = item.ground_truth_schema_field.split("|")
        assert all(names), f"empty alias in {item.source_field}"
        assert all(n == n.strip() and " " not in n for n in names), item.source_field
        assert len(names) == len(set(names)), f"duplicate alias in {item.source_field}"