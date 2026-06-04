from hashlib import sha256
from string import hexdigits

from django.contrib.auth.hashers import check_password, make_password
from django.utils.crypto import constant_time_compare
from django.utils.http import url_has_allowed_host_and_scheme


AUTH_STATUS_SESSION_KEY = "auth_status_message"
LAST_ACTIVITY_SESSION_KEY = "last_activity_at"


def hash_account_password(raw_password):
    return make_password(raw_password)


def verify_account_password(account, raw_password):
    stored_hash = (getattr(account, "password_hash", "") or "").strip()
    if not stored_hash or not raw_password:
        return False

    def setter(new_password):
        account.password_hash = make_password(new_password)
        account.save(update_fields=["password_hash"])

    is_legacy_sha256 = len(stored_hash) == 64 and all(char in hexdigits for char in stored_hash)
    if is_legacy_sha256:
        legacy_hash = sha256(raw_password.encode("utf-8")).hexdigest()
        matches = constant_time_compare(legacy_hash, stored_hash)
        if matches:
            setter(raw_password)
        return matches

    try:
        return check_password(raw_password, stored_hash, setter=setter)
    except ValueError:
        return False


def set_auth_status_message(request, message, level="error"):
    request.session[AUTH_STATUS_SESSION_KEY] = {
        "message": message,
        "level": level,
    }
    request.session.modified = True


def pop_auth_status_message(request):
    payload = request.session.pop(AUTH_STATUS_SESSION_KEY, None)
    if not isinstance(payload, dict):
        return None

    message = (payload.get("message") or "").strip()
    level = (payload.get("level") or "error").strip() or "error"
    if not message:
        return None

    return {
        "message": message,
        "level": level,
    }


def is_safe_redirect_url(request, redirect_to):
    if not redirect_to:
        return False

    return url_has_allowed_host_and_scheme(
        url=redirect_to,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    )
