from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone

from .security import LAST_ACTIVITY_SESSION_KEY, set_auth_status_message


class RoleSessionSecurityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if self._should_skip_tracking(request):
            return self.get_response(request)

        if self._session_has_expired(request):
            # Clear all role-related session data before logout to prevent
            # stale role data from leaking into the new anonymous session.
            request.session.pop("tab_auth_contexts", None)
            request.session.pop("account_role", None)
            request.session.pop("display_name", None)
            request.session.pop("account_id", None)
            request.session.pop("account_email", None)
            request.session.pop("customer_plan_locked", None)
            logout(request)
            set_auth_status_message(
                request,
                "Your session expired because of inactivity. Please sign in again.",
            )
            login_params = {"next": request.get_full_path()}
            tab_id = (
                request.POST.get("tab_id")
                or request.GET.get("tab_id")
                or ""
            ).strip()
            if tab_id:
                login_params["tab_id"] = tab_id
            return redirect(f"{reverse('login')}?{urlencode(login_params)}")

        response = self.get_response(request)

        if self._has_active_session(request):
            request.session[LAST_ACTIVITY_SESSION_KEY] = timezone.now().timestamp()
            request.session.modified = True

        return response

    def _should_skip_tracking(self, request):
        return request.path.startswith("/static/") or request.path.startswith("/media/")

    def _has_active_session(self, request):
        tab_contexts = request.session.get("tab_auth_contexts")
        return (
            request.user.is_authenticated
            or bool(request.session.get("account_role"))
            or (isinstance(tab_contexts, dict) and bool(tab_contexts))
        )

    def _session_has_expired(self, request):
        if not self._has_active_session(request):
            return False

        last_activity = request.session.get(LAST_ACTIVITY_SESSION_KEY)
        if not isinstance(last_activity, (int, float)):
            return False

        timeout_seconds = int(getattr(settings, "AUTH_IDLE_TIMEOUT_SECONDS", 1800))
        idle_seconds = timezone.now().timestamp() - last_activity
        return idle_seconds >= timeout_seconds
