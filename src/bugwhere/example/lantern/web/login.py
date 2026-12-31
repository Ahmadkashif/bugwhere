"""Sign in with a password."""
import hashlib
import hmac


def check_password(given, salt, stored):
    made = hashlib.pbkdf2_hmac("sha256", given.encode(), salt, 600_000)
    return hmac.compare_digest(made, stored)
