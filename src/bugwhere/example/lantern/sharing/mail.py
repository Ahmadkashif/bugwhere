"""Send a few photos by mail."""
from email.message import EmailMessage

LIMIT = 20 * 1024 * 1024


def build_mail(sender, to, photos):
    mail = EmailMessage()
    mail["From"], mail["To"], mail["Subject"] = sender, to, f"{len(photos)} photos"
    total = 0
    for photo in photos:
        data = photo.read_bytes()
        total += len(data)
        if total > LIMIT:
            raise ValueError("These photos are too large for one mail")
        mail.add_attachment(data, maintype="image", subtype="jpeg", filename=photo.name)
    return mail
