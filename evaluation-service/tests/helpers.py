from app.models.evaluation import Mapping

TRUTH = {
    "emp_no": {"employee_id"},
    "mail_address": {"email"},
    "monthly_pay": {"salary"},
}

def m(source, target, conf=0.98):
    return Mapping(source=source, target=target, confidence=conf)