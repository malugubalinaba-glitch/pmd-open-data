import csv, io
from django.conf import settings
from django.core.exceptions import ValidationError
def inspect_csv(upload):
    if upload.size > settings.MAX_UPLOAD_BYTES: raise ValidationError(f"CSV exceeds the {settings.MAX_UPLOAD_BYTES // 1024 // 1024} MB upload limit.")
    try: raw = upload.read().decode("utf-8-sig")
    except (UnicodeDecodeError, AttributeError): raise ValidationError("CSV must be UTF-8 encoded.")
    finally: upload.seek(0)
    reader = csv.DictReader(io.StringIO(raw))
    if not reader.fieldnames or any(not h.strip() for h in reader.fieldnames): raise ValidationError("CSV must include non-empty headers.")
    rows = list(reader)
    return reader.fieldnames, rows

