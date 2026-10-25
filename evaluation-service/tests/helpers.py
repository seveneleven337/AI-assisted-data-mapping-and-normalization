from app.models.evaluation import Mapping
from app.models.evaluation import ProposedField, ProposedSchema

CATEGORIES = {"emp_no": "easy", "mail_address": "easy", "monthly_pay": "synonym"}

TRUTH = {
    "emp_no": {"employee_id"},
    "mail_address": {"email"},
    "monthly_pay": {"salary"},
}

def m(source, target, conf=0.98):
    return Mapping(source=source, target=target, confidence=conf)

def f(name, *sources):
    return ProposedField(name=name, sources=list(sources))

def schema(*fields):
    return ProposedSchema(fields=list(fields))