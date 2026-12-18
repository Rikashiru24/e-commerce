from email_validator import validate_email, EmailNotValidError


def check_email_validity(user_email):
    try:
        email_info = validate_email(user_email, check_deliverability=True)
        return True, email_info.normalized
    except EmailNotValidError as e:
        return False, str(e)
