import re
from django.core.exceptions import ValidationError

class StrongPasswordValidator:
    message = "Use at least 8 characters with an uppercase letter, lowercase letter, number, and symbol."

    def validate(self, password, user=None):
        checks = [len(password) >= 8, bool(re.search(r"[A-Z]", password)), bool(re.search(r"[a-z]", password)), bool(re.search(r"\d", password)), bool(re.search(r"[^A-Za-z0-9]", password))]
        if not all(checks): raise ValidationError(self.message, code="password_too_weak")

    def get_help_text(self):
        return self.message
