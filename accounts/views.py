from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, JsonResponse
from django.middleware.csrf import rotate_token
from django.shortcuts import get_object_or_404, render, redirect
from django.db.models import CharField, Prefetch, Q
from django.db.models.functions import Cast
from django.utils.cache import add_never_cache_headers
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods
from datetime import date, timedelta
import calendar
from urllib.parse import urlencode
from .forms import CustomerDashboardForm, CustomerStoryForm, GiftingCustomizationForm, GiftingProductForm, VendorDashboardForm
from .google_holidays import GoogleHolidayCalendarError, get_google_india_holidays_month
from .models import (
    ACCESS_STATUS_CHOICES,
    Customer,
    CustomerBooking,
    CUISINE_PREFERENCE_CHOICES,
    CustomerStory,
    EVENT_DAY_CHOICES,
    FOOD_PREFERENCE_CHOICES,
    GUEST_COUNT_CHOICES,
    GiftingCustomization,
    GiftingProduct,
    ROOM_REQUIREMENT_CHOICES,
    SERVICE_TYPE_CHOICES,
    STORY_CATEGORY_CHOICES,
    STYLE_THEME_CHOICES,
    VENUE_TYPE_CHOICES,
    VENUE_REQUIREMENT_CHOICES,
    Vendor,
    VendorAvailability,
    VendorCalendarEvent,
    VendorPhoto,
    VENDOR_REQUIREMENT_CHOICES,
    WEDDING_EVENT_CHOICES,
    SupportMessageAttachment,
    WeddingPlan,
    WEDDING_TYPE_CHOICES,
)
from .security import (
    hash_account_password,
    is_safe_redirect_url,
    pop_auth_status_message,
    set_auth_status_message,
    verify_account_password,
)
from .support_realtime import (
    get_support_presence_state,
    publish_support_message_created,
    publish_support_messages_read,
)
from .support_service import (
    SUPPORT_CUSTOMER_ROLE,
    SUPPORT_SUPERADMIN_ROLE,
    SUPPORT_VENDOR_ROLE,
    SupportChatError,
    build_admin_chat_payload,
    build_admin_notification_payload,
    build_customer_chat_payload,
    build_vendor_chat_payload,
    get_admin_conversation,
    get_admin_notification_unread_count,
    get_admin_unread_count,
    get_customer_unread_count,
    get_or_create_customer_conversation,
    get_or_create_vendor_conversation,
    get_support_attachment_config,
    get_vendor_unread_count,
    mark_admin_conversation_notifications_read,
    mark_admin_notification_read,
    mark_all_admin_notifications_read,
    mark_conversation_read,
    post_support_message,
    serialize_admin_conversation_detail,
)


ACCESS_BLOCK_MESSAGES = {
    "pending": "Your account is waiting for super admin approval.",
    "disabled": "Your account has been disabled. Please contact the super admin.",
    "restricted": "Your account is currently restricted. Please contact the super admin.",
}

AUTH_TAB_PARAM = "tab_id"
TAB_AUTH_SESSION_KEY = "tab_auth_contexts"


def _customer_has_saved_plan(customer):
    if not customer:
        return False

    return WeddingPlan.objects.filter(customer=customer).exists()


def _build_customer_countdown_context(plan):
    target_date = getattr(plan, "wedding_date", None)
    days_remaining = max((target_date - date.today()).days, 0) if target_date else None

    return {
        "countdown_has_target_date": bool(target_date),
        "countdown_target_date": target_date.isoformat() if target_date else "",
        "countdown_target_date_display": target_date.strftime("%b %d, %Y") if target_date else "",
        "countdown_days_remaining": days_remaining,
    }


def _persist_login_session(request):
    request.session.set_expiry(settings.SESSION_COOKIE_AGE)
    if not request.session.session_key:
        request.session.save()
    request.session.modified = True
    request.session.save()


def _get_request_tab_id(request):
    return (
        request.POST.get(AUTH_TAB_PARAM)
        or request.GET.get(AUTH_TAB_PARAM)
        or ""
    ).strip()[:128]


def _get_tab_auth_contexts(request):
    contexts = request.session.get(TAB_AUTH_SESSION_KEY, {})
    return contexts if isinstance(contexts, dict) else {}


def _save_tab_auth_contexts(request, contexts):
    request.session[TAB_AUTH_SESSION_KEY] = contexts
    _persist_login_session(request)


def _build_route_with_current_tab(request, route_name, extra_query=None):
    params = {}
    current_tab_id = _get_request_tab_id(request)
    if current_tab_id:
        params[AUTH_TAB_PARAM] = current_tab_id
    if extra_query:
        params.update(
            {
                key: value
                for key, value in extra_query.items()
                if value not in (None, "")
            }
        )

    url = reverse(route_name)
    if params:
        return f"{url}?{urlencode(params, doseq=True)}"
    return url


def _append_current_tab_query(request, url):
    current_tab_id = _get_request_tab_id(request)
    if not current_tab_id:
        return url

    separator = "&" if "?" in url else "?"
    return f"{url}{separator}{urlencode({AUTH_TAB_PARAM: current_tab_id})}"


def _get_safe_next_url(request):
    next_url = (request.POST.get("next") or request.GET.get("next") or "").strip()
    if is_safe_redirect_url(request, next_url):
        return next_url
    return ""


def _get_current_tab_auth_payload(request):
    tab_id = _get_request_tab_id(request)
    contexts = _get_tab_auth_contexts(request)
    payload = contexts.get(tab_id) if tab_id else None

    if payload:
        return payload

    # When a tab_id is present but not found in contexts, the tab has no
    # authenticated session. Do NOT fall back to legacy keys — those belong
    # to whichever role logged in last and would cause cross-tab leakage.
    if tab_id:
        return None

    # Legacy fallback: only used when NO tab_id is provided at all
    # (e.g. old bookmarks / direct URL access without the tab_id param).
    legacy_role = request.session.get("account_role")
    if legacy_role in {"customer", "vendor", "superuser"}:
        payload = {
            "role": legacy_role,
            "display_name": request.session.get("display_name", ""),
            "account_id": request.session.get("account_id"),
            "account_email": request.session.get("account_email"),
            "customer_plan_locked": request.session.get("customer_plan_locked", False),
        }
        return payload

    return None


def _set_custom_session(request, role, display_name, account_id=None, email=None):
    request.session.cycle_key()
    rotate_token(request)
    request.session.pop("auth_status_message", None)
    payload = {
        "role": role,
        "display_name": display_name,
        "account_id": account_id,
        "account_email": email,
        "customer_plan_locked": False,
    }
    tab_id = _get_request_tab_id(request)
    if tab_id:
        contexts = _get_tab_auth_contexts(request)
        contexts[tab_id] = payload
        _save_tab_auth_contexts(request, contexts)

    request.session["account_role"] = role
    request.session["display_name"] = display_name
    request.session["account_id"] = account_id
    request.session["account_email"] = email
    request.session["customer_plan_locked"] = False
    _persist_login_session(request)
    request.session.modified = True


def _clear_custom_session(request, clear_all=False):
    tab_id = _get_request_tab_id(request)
    if clear_all:
        request.session.pop(TAB_AUTH_SESSION_KEY, None)
        request.session.pop("account_role", None)
        request.session.pop("display_name", None)
        request.session.pop("account_id", None)
        request.session.pop("account_email", None)
        request.session.pop("customer_plan_locked", None)
    elif tab_id:
        contexts = _get_tab_auth_contexts(request)
        if tab_id in contexts:
            contexts.pop(tab_id, None)
            _save_tab_auth_contexts(request, contexts)
        # Only clear legacy keys if no other tab contexts remain.
        # Otherwise another tab may depend on them.
        remaining = _get_tab_auth_contexts(request)
        if not remaining:
            request.session.pop("account_role", None)
            request.session.pop("display_name", None)
            request.session.pop("account_id", None)
            request.session.pop("account_email", None)
            request.session.pop("customer_plan_locked", None)
    else:
        # No tab_id and not clear_all: clear legacy keys only
        request.session.pop("account_role", None)
        request.session.pop("display_name", None)
        request.session.pop("account_id", None)
        request.session.pop("account_email", None)
        request.session.pop("customer_plan_locked", None)


def _is_superuser(request):
    return request.user.is_authenticated and request.user.is_superuser


def _get_active_auth_context(request):
    tab_id = _get_request_tab_id(request)
    auth_payload = _get_current_tab_auth_payload(request)
    account_role = auth_payload.get("role") if auth_payload else None

    if account_role == "customer":
        customer = _get_customer_from_session(request)
        if customer:
            return {
                "role": "customer",
                "customer": customer,
                "vendor": None,
                "is_superuser": False,
            }
        _clear_custom_session(request)

    if account_role == "vendor":
        vendor = _get_vendor_from_session(request)
        if vendor:
            return {
                "role": "vendor",
                "customer": None,
                "vendor": vendor,
                "is_superuser": False,
            }
        _clear_custom_session(request)

    if account_role == "superuser" and _is_superuser(request):
        return {
            "role": "superuser",
            "customer": None,
            "vendor": None,
            "is_superuser": True,
        }

    # When NO tab_id is present, a Django-authenticated superuser gets access.
    # This handles: direct URL access, force_login in tests, and legacy bookmarks.
    # Cross-tab leakage is already prevented in _get_current_tab_auth_payload:
    # if a tab_id IS present but misses its context, we return None (not legacy keys),
    # so a vendor/customer tab can never leak into the superuser fallback below.
    if not tab_id and _is_superuser(request):
        return {
            "role": "superuser",
            "customer": None,
            "vendor": None,
            "is_superuser": True,
        }

    return {
        "role": None,
        "customer": None,
        "vendor": None,
        "is_superuser": False,
    }


def _add_no_store(response):
    add_never_cache_headers(response)
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0, private"
    response["Pragma"] = "no-cache"
    response["Expires"] = "0"
    return response


def _build_authenticated_home_url(request, auth_context):
    if auth_context["role"] == "customer":
        customer = auth_context["customer"]
        if customer and _customer_has_saved_plan(customer):
            return _build_route_with_current_tab(request, "customer_plan_success")
        return _build_route_with_current_tab(request, "customer_page")

    if auth_context["role"] == "vendor":
        return _build_route_with_current_tab(request, "vendor_page")

    if auth_context["role"] == "superuser":
        return _build_route_with_current_tab(request, "superuser_dashboard")

    return reverse("login")


def _build_support_chat_widget_context(request, customer):
    support_ws_path = _append_current_tab_query(request, "/ws/support/customer/")
    attachment_config = get_support_attachment_config()
    return {
        "support_chat_enabled": customer is not None,
        "support_chat_history_url": _build_route_with_current_tab(request, "support_chat_history"),
        "support_chat_send_url": _build_route_with_current_tab(request, "support_chat_send"),
        "support_chat_mark_read_url": _build_route_with_current_tab(request, "support_chat_mark_read"),
        "support_chat_ws_path": support_ws_path,
        "support_chat_unread_count": get_customer_unread_count(customer) if customer else 0,
        "support_attachment_accept": ",".join(attachment_config["allowed_extensions"]),
        "support_attachment_max_bytes": attachment_config["max_bytes"],
        "support_attachment_max_files": attachment_config["max_files"],
    }


def _build_vendor_support_panel_context(request, vendor):
    support_ws_path = _append_current_tab_query(request, "/ws/support/vendor/")
    attachment_config = get_support_attachment_config()
    return {
        "vendor_support_enabled": vendor is not None,
        "vendor_support_history_url": _build_route_with_current_tab(request, "vendor_support_chat_history"),
        "vendor_support_send_url": _build_route_with_current_tab(request, "vendor_support_chat_send"),
        "vendor_support_mark_read_url": _build_route_with_current_tab(request, "vendor_support_chat_mark_read"),
        "vendor_support_ws_path": support_ws_path,
        "vendor_support_unread_count": get_vendor_unread_count(vendor) if vendor else 0,
        "support_attachment_accept": ",".join(attachment_config["allowed_extensions"]),
        "support_attachment_max_bytes": attachment_config["max_bytes"],
        "support_attachment_max_files": attachment_config["max_files"],
    }


def _build_support_admin_panel_context(request):
    support_ws_path = _append_current_tab_query(request, "/ws/support/admin/")
    attachment_config = get_support_attachment_config()
    detail_url = _append_current_tab_query(
        request,
        reverse("support_admin_conversation_detail", args=[0]),
    )
    send_url = _append_current_tab_query(
        request,
        reverse("support_admin_conversation_send", args=[0]),
    )
    mark_read_url = _append_current_tab_query(
        request,
        reverse("support_admin_conversation_mark_read", args=[0]),
    )
    support_payload = build_admin_chat_payload()
    return {
        "support_admin_enabled": True,
        "support_admin_ws_path": support_ws_path,
        "support_admin_notifications_url": _build_route_with_current_tab(
            request,
            "support_admin_notifications",
        ),
        "support_admin_notification_mark_url_template": _append_current_tab_query(
            request,
            reverse("support_admin_notification_mark", args=[0]),
        ),
        "support_admin_notifications_mark_all_url": _build_route_with_current_tab(
            request,
            "support_admin_notifications_mark_all",
        ),
        "support_admin_list_url": _build_route_with_current_tab(
            request,
            "support_admin_conversation_list",
        ),
        "support_admin_detail_url_template": detail_url,
        "support_admin_send_url_template": send_url,
        "support_admin_mark_read_url_template": mark_read_url,
        "support_conversation_count": len(support_payload["conversations"]),
        "support_unread_count": support_payload["unread_count"],
        "support_notification_unread_count": get_admin_notification_unread_count(request.user),
        "support_attachment_accept": ",".join(attachment_config["allowed_extensions"]),
        "support_attachment_max_bytes": attachment_config["max_bytes"],
        "support_attachment_max_files": attachment_config["max_files"],
    }


def _build_vendor_support_admin_panel_context(request):
    support_ws_path = _append_current_tab_query(request, "/ws/support/admin/")
    attachment_config = get_support_attachment_config()
    detail_url = _append_current_tab_query(
        request,
        reverse("vendor_support_admin_conversation_detail", args=[0]),
    )
    send_url = _append_current_tab_query(
        request,
        reverse("vendor_support_admin_conversation_send", args=[0]),
    )
    mark_read_url = _append_current_tab_query(
        request,
        reverse("vendor_support_admin_conversation_mark_read", args=[0]),
    )
    support_payload = build_admin_chat_payload(actor_role=SUPPORT_VENDOR_ROLE)
    return {
        "vendor_support_admin_enabled": True,
        "vendor_support_admin_ws_path": support_ws_path,
        "vendor_support_admin_list_url": _build_route_with_current_tab(
            request,
            "vendor_support_admin_conversation_list",
        ),
        "vendor_support_admin_detail_url_template": detail_url,
        "vendor_support_admin_send_url_template": send_url,
        "vendor_support_admin_mark_read_url_template": mark_read_url,
        "vendor_support_conversation_count": len(support_payload["conversations"]),
        "vendor_support_unread_admin_count": support_payload["unread_count"],
        "support_attachment_accept": ",".join(attachment_config["allowed_extensions"]),
        "support_attachment_max_bytes": attachment_config["max_bytes"],
        "support_attachment_max_files": attachment_config["max_files"],
    }


def _redirect_access_denied(request, auth_context):
    if auth_context["role"]:
        set_auth_status_message(
            request,
            "You do not have permission to open that page with the current account.",
        )
        response = redirect(
            _build_route_with_current_tab(
                request,
                "access_denied",
                {"next": request.get_full_path()},
            )
        )
        return _add_no_store(response)

    login_url = _build_route_with_current_tab(
        request,
        "login",
        {"next": request.get_full_path()},
    )
    return _add_no_store(redirect(login_url))


def _json_auth_error(request, auth_context, message, *, status=403):
    login_url = _build_route_with_current_tab(
        request,
        "login",
        {"next": request.get_full_path()},
    )
    return JsonResponse(
        {
            "error": message,
            "role": auth_context["role"],
            "redirect_url": login_url,
        },
        status=status,
    )


def _role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            auth_context = _get_active_auth_context(request)
            if auth_context["role"] not in allowed_roles:
                return _redirect_access_denied(request, auth_context)

            request.auth_context = auth_context
            response = view_func(request, *args, **kwargs)
            return _add_no_store(response)

        return wrapped

    return decorator


def _get_customer_from_session(request):
    auth_payload = _get_current_tab_auth_payload(request)
    if not auth_payload or auth_payload.get("role") != "customer":
        return None

    customer_id = auth_payload.get("account_id")
    if customer_id:
        customer = Customer.objects.filter(pk=customer_id).first()
        if customer:
            return customer

    account_email = auth_payload.get("account_email")
    if account_email:
        customer = Customer.objects.filter(email=account_email).first()
        if customer:
            _set_custom_session(request, "customer", customer.name, customer.pk, customer.email)
            request.session["customer_plan_locked"] = _customer_has_saved_plan(customer)
            request.session.modified = True
            return customer

    display_name = auth_payload.get("display_name")
    if display_name:
        customer = Customer.objects.filter(name=display_name).order_by("pk").first()
        if customer:
            _set_custom_session(request, "customer", customer.name, customer.pk, customer.email)
            request.session["customer_plan_locked"] = _customer_has_saved_plan(customer)
            request.session.modified = True
            return customer

    return None


def _get_vendor_from_session(request):
    auth_payload = _get_current_tab_auth_payload(request)
    if not auth_payload or auth_payload.get("role") != "vendor":
        return None

    vendor_id = auth_payload.get("account_id")
    if vendor_id:
        vendor = Vendor.objects.filter(pk=vendor_id).first()
        if vendor:
            return vendor

    account_email = auth_payload.get("account_email")
    if account_email:
        vendor = Vendor.objects.filter(email=account_email).first()
        if vendor:
            _set_custom_session(request, "vendor", vendor.owner_name, vendor.pk, vendor.email)
            return vendor

    display_name = auth_payload.get("display_name")
    if display_name:
        vendor = Vendor.objects.filter(owner_name=display_name).order_by("pk").first()
        if vendor:
            _set_custom_session(request, "vendor", vendor.owner_name, vendor.pk, vendor.email)
            return vendor

    return None


def _join_values(values):
    return ",".join(values)


def _split_values(value):
    if not value:
        return []
    return [item for item in value.split(",") if item]


def _parse_iso_date(raw_value):
    if not raw_value:
        return None

    try:
        return date.fromisoformat(raw_value)
    except ValueError:
        return None


def _parse_iso_date_list(raw_value):
    if not raw_value:
        return []

    parsed_dates = []
    for item in raw_value.split(","):
        parsed_date = _parse_iso_date(item.strip())
        if parsed_date and parsed_date not in parsed_dates:
            parsed_dates.append(parsed_date)

    return sorted(parsed_dates)


def _build_vendor_match_results(selected_date):
    if not selected_date:
        return [], 0

    vendor_ids = (
        VendorAvailability.objects.filter(
            available_date=selected_date,
            vendor__status="active",
        )
        .values_list("vendor_id", flat=True)
        .distinct()
    )
    vendors = (
        Vendor.objects.filter(id__in=vendor_ids, status="active")
        .prefetch_related(
            Prefetch(
                "photos",
                queryset=VendorPhoto.objects.exclude(image="").order_by("uploaded_at", "pk"),
                to_attr="album_photos",
            )
        )
        .order_by("business_name", "pk")
    )

    matched_venues = []
    for vendor in vendors:
        venue_photos = list(vendor.album_photos)
        if not venue_photos:
            continue

        cover_photo_url = f"{settings.MEDIA_URL}{venue_photos[0].image.name}"
        matched_venues.append(
            {
                "venue_id": vendor.pk,
                "vendor_id": vendor.pk,
                "venue_name": vendor.business_name,
                "cover_photo_url": cover_photo_url,
                "photo_url": cover_photo_url,
                "photo_count": len(venue_photos),
            }
        )

    return matched_venues, len(matched_venues)


def _parse_int(raw_value, default):
    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return default


def _resolve_vendor_calendar_state(request):
    today = date.today()
    selected_dates_were_submitted = (
        "calendar_selected_dates" in request.POST
        or "selected_dates" in request.GET
    )
    raw_selected_date = (
        request.POST.get("calendar_selected_date")
        or request.GET.get("selected_date")
        or ""
    ).strip()
    raw_selected_dates = (
        request.POST.get("calendar_selected_dates")
        or request.GET.get("selected_dates")
        or ""
    ).strip()
    selected_date = _parse_iso_date(raw_selected_date)
    selected_dates = _parse_iso_date_list(raw_selected_dates)

    default_year = selected_date.year if selected_date else today.year
    default_month = selected_date.month if selected_date else today.month

    calendar_year = _parse_int(
        request.POST.get("calendar_year") or request.GET.get("calendar_year"),
        default_year,
    )
    calendar_month = _parse_int(
        request.POST.get("calendar_month") or request.GET.get("calendar_month"),
        default_month,
    )

    if calendar_year < 2020 or calendar_year > 2035:
        calendar_year = default_year
    if calendar_month < 1 or calendar_month > 12:
        calendar_month = default_month

    selected_dates = [
        parsed_date
        for parsed_date in selected_dates
        if parsed_date.year == calendar_year and parsed_date.month == calendar_month
    ]

    if (
        selected_date
        and selected_date.year == calendar_year
        and selected_date.month == calendar_month
        and (selected_dates or not selected_dates_were_submitted)
    ):
        if selected_date not in selected_dates:
            selected_dates.append(selected_date)
            selected_dates.sort()
    elif selected_date:
        selected_date = None

    if not selected_date:
        if selected_dates:
            selected_date = selected_dates[0]
        elif today.year == calendar_year and today.month == calendar_month:
            selected_date = today
        else:
            selected_date = date(calendar_year, calendar_month, 1)

    if not selected_dates and not selected_dates_were_submitted:
        selected_dates = [selected_date]

    return calendar_year, calendar_month, selected_date, selected_dates


def _build_vendor_calendar_context(
    vendor,
    calendar_year,
    calendar_month,
    selected_date,
    selected_dates,
    event_form_mode="create",
    event_form_event_id="",
    event_form_title="",
    event_form_details="",
):
    month_start = date(calendar_year, calendar_month, 1)
    month_end = date(calendar_year, calendar_month, calendar.monthrange(calendar_year, calendar_month)[1])
    previous_month = month_start - timedelta(days=1)
    next_month = month_end + timedelta(days=1)
    holiday_payload = None
    holiday_error = ""
    holiday_map = {}

    try:
        holiday_payload = get_google_india_holidays_month(calendar_year, calendar_month)
    except GoogleHolidayCalendarError as exc:
        holiday_error = str(exc)

    if holiday_payload:
        for festival in holiday_payload["festivals"]:
            for visible_date in festival["dates_in_month"]:
                holiday_map.setdefault(visible_date, []).append(festival)

    month_availability_dates = set(
        vendor.availability_dates.filter(
            available_date__range=(month_start, month_end),
        ).values_list("available_date", flat=True)
    ) if vendor else set()
    month_events = list(
        vendor.calendar_events.filter(
            event_date__year=calendar_year,
            event_date__month=calendar_month,
        )
    ) if vendor else []
    event_map = {}
    for event in month_events:
        event_map.setdefault(event.event_date, []).append(event)

    month_weeks = []
    selected_date_set = set(selected_dates)
    month_calendar = calendar.Calendar(firstweekday=6)
    for week in month_calendar.monthdatescalendar(calendar_year, calendar_month):
        week_cells = []
        for day in week:
            day_events = event_map.get(day, [])
            day_holidays = holiday_map.get(day.isoformat(), [])
            week_cells.append(
                {
                    "date": day,
                    "iso_date": day.isoformat(),
                    "day_number": day.day,
                    "in_month": day.month == calendar_month,
                    "is_today": day == date.today(),
                    "is_selected": day in selected_date_set,
                    "is_primary_selected": day == selected_date,
                    "is_available": day in month_availability_dates,
                    "event_count": len(day_events),
                    "preview_titles": [event.title for event in day_events[:2]],
                    "holiday_count": len(day_holidays),
                    "holiday_titles": [festival["title"] for festival in day_holidays[:2]],
                    "holiday_extra_count": max(len(day_holidays) - 2, 0),
                    "holiday_entries": day_holidays,
                }
            )
        month_weeks.append(week_cells)

    selected_events = [
        event for event in month_events
        if event.event_date == selected_date
    ]
    selected_holidays = holiday_map.get(selected_date.isoformat(), [])

    return {
        "vendor_calendar_year": calendar_year,
        "vendor_calendar_month": calendar_month,
        "vendor_calendar_month_label": f"{calendar.month_name[calendar_month]} {calendar_year}",
        "vendor_calendar_weeks": month_weeks,
        "vendor_calendar_weekdays": ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
        "vendor_calendar_selected_date": selected_date,
        "vendor_calendar_selected_date_iso": selected_date.isoformat(),
        "vendor_calendar_selected_dates": selected_dates,
        "vendor_calendar_selected_dates_iso": ",".join(
            selected_day.isoformat() for selected_day in selected_dates
        ),
        "vendor_calendar_selected_dates_labels": [
            selected_day.strftime("%d %b %Y") for selected_day in selected_dates
        ],
        "vendor_calendar_selected_count": len(selected_dates),
        "vendor_calendar_selected_label": selected_date.strftime("%d %b %Y"),
        "vendor_calendar_selected_events": selected_events,
        "vendor_calendar_selected_holidays": selected_holidays,
        "vendor_calendar_event_count": len(month_events),
        "vendor_calendar_availability_count": len(month_availability_dates),
        "vendor_calendar_holiday_count": len(holiday_payload["festivals"]) if holiday_payload else 0,
        "vendor_calendar_holiday_source_name": holiday_payload["source"]["name"] if holiday_payload else "",
        "vendor_calendar_holiday_source_url": holiday_payload["source"]["url"] if holiday_payload else "",
        "vendor_calendar_holiday_error": holiday_error,
        "vendor_calendar_selected_is_available": selected_date in month_availability_dates,
        "vendor_calendar_selected_available_count": len(
            [selected_day for selected_day in selected_dates if selected_day in month_availability_dates]
        ),
        "vendor_calendar_month_choices": [
            (month_number, calendar.month_name[month_number])
            for month_number in range(1, 13)
        ],
        "vendor_calendar_year_choices": [date.today().year, date.today().year + 1],
        "vendor_calendar_previous_month": previous_month.month,
        "vendor_calendar_previous_year": previous_month.year,
        "vendor_calendar_next_month": next_month.month,
        "vendor_calendar_next_year": next_month.year,
        "vendor_calendar_event_form_mode": event_form_mode,
        "vendor_calendar_event_form_id": event_form_event_id,
        "vendor_calendar_event_form_title": event_form_title,
        "vendor_calendar_event_form_details": event_form_details,
    }


# ================================
# LOGIN
# ================================

def auth_hub(request):
    action = request.POST.get("action") or request.GET.get("action")
    if not action and request.method == "POST":
        if "business_name" in request.POST:
            action = "vendor_signup"
        elif "name" in request.POST:
            action = "customer_signup"
        else:
            action = "login"
            
    if action == "customer_signup":
        return customer_signup(request)
    if action == "vendor_signup":
        return vendor_signup(request)
    return login_view(request)

def login_view(request):
    next_url = _get_safe_next_url(request)
    admin_only = request.POST.get("admin_only") == "1" or request.GET.get("admin") == "1"
    auth_context = _get_active_auth_context(request)
    auth_status = pop_auth_status_message(request)

    if admin_only and auth_context["is_superuser"]:
        return redirect(next_url or "superuser_dashboard")

    if request.method == "GET" and not admin_only:
        customer = auth_context["customer"]
        if customer:
            if _customer_has_saved_plan(customer):
                request.session["customer_plan_locked"] = True
                request.session.modified = True
                return redirect(_build_route_with_current_tab(request, "customer_plan_success"))
            return redirect(_build_route_with_current_tab(request, "customer_page"))

        vendor = auth_context["vendor"]
        if vendor:
            return redirect(_build_route_with_current_tab(request, "vendor_page"))

    if request.method == "GET" and auth_context["is_superuser"]:
        return redirect(next_url or _build_route_with_current_tab(request, "superuser_dashboard"))

    if request.method == "POST":
        identifier = (request.POST.get("identifier") or "").strip()
        password = request.POST.get("password") or ""

        if not identifier or not password:
            return render(
                request,
                "accounts/login.html",
                {
                    "error": "Enter both your identifier and password.",
                    "status_message": auth_status,
                    "admin_only": admin_only,
                    "next_url": next_url,
                    "current_tab_id": _get_request_tab_id(request),
                },
            )

        admin_user = authenticate(
            request,
            username=identifier,
            password=password,
        )
        if not admin_user:
            user_model = get_user_model()
            matched_admin = user_model.objects.filter(email__iexact=identifier).order_by("pk").first()
            if matched_admin:
                admin_user = authenticate(
                    request,
                    username=matched_admin.get_username(),
                    password=password,
                )
        if admin_user and admin_user.is_superuser:
            login(request, admin_user)
            _clear_custom_session(request)
            _set_custom_session(
                request,
                "superuser",
                admin_user.username,
                admin_user.pk,
                admin_user.email,
            )
            _persist_login_session(request)
            return redirect(next_url or _build_route_with_current_tab(request, "superuser_dashboard"))

        vendor = Vendor.objects.filter(
            Q(email=identifier) | Q(license_number=identifier),
        ).first()
        customer = Customer.objects.filter(
            Q(email=identifier) | Q(license_number=identifier),
        ).first()

        if admin_only:
            return render(
                request,
                "accounts/login.html",
                {
                    "error": "Admin login required to access the admin dashboard.",
                    "status_message": auth_status,
                    "admin_only": True,
                    "next_url": next_url,
                    "current_tab_id": _get_request_tab_id(request),
                },
            )

        if vendor and verify_account_password(vendor, password):
            if vendor.status != "active":
                return render(
                    request,
                    "accounts/login.html",
                    {
                        "error": ACCESS_BLOCK_MESSAGES.get(vendor.status, "Your vendor access is unavailable."),
                        "status_message": auth_status,
                        "admin_only": admin_only,
                        "next_url": next_url,
                        "current_tab_id": _get_request_tab_id(request),
                    },
                )
            _set_custom_session(request, "vendor", vendor.owner_name, vendor.pk, vendor.email)
            return redirect(_build_route_with_current_tab(request, "vendor_page"))

        if customer and verify_account_password(customer, password):
            if customer.status != "active":
                return render(
                    request,
                    "accounts/login.html",
                    {
                        "error": ACCESS_BLOCK_MESSAGES.get(customer.status, "Your customer access is unavailable."),
                        "status_message": auth_status,
                        "admin_only": admin_only,
                        "next_url": next_url,
                        "current_tab_id": _get_request_tab_id(request),
                    },
                )
            _set_custom_session(request, "customer", customer.name, customer.pk, customer.email)
            request.session["customer_plan_locked"] = _customer_has_saved_plan(customer)
            _persist_login_session(request)
            request.session.modified = True
            if _customer_has_saved_plan(customer):
                return redirect(_build_route_with_current_tab(request, "customer_plan_success"))
            return redirect(_build_route_with_current_tab(request, "customer_page"))

        return render(
            request,
            "accounts/login.html",
            {
                "error": "Invalid email or license number, or password.",
                "status_message": auth_status,
                "admin_only": admin_only,
                "next_url": next_url,
                "current_tab_id": _get_request_tab_id(request),
            }
        )

    return render(
        request,
        "accounts/login.html",
        {
            "status_message": auth_status,
            "admin_only": admin_only,
            "next_url": next_url,
            "current_tab_id": _get_request_tab_id(request),
        },
    )


@require_http_methods(["POST"])
def logout_view(request):
    auth_context = _get_active_auth_context(request)
    current_tab_id = _get_request_tab_id(request)
    login_url = reverse("login")
    if current_tab_id:
        login_url = f"{login_url}?{urlencode({AUTH_TAB_PARAM: current_tab_id})}"

    if auth_context["role"] == "superuser":
        _clear_custom_session(request)
        remaining_contexts = _get_tab_auth_contexts(request)
        has_other_superuser_tabs = any(
            payload.get("role") == "superuser"
            for payload in remaining_contexts.values()
            if isinstance(payload, dict)
        )

        if has_other_superuser_tabs and current_tab_id:
            return _add_no_store(redirect(login_url))

        filtered_contexts = {
            tab_id: payload
            for tab_id, payload in remaining_contexts.items()
            if not (isinstance(payload, dict) and payload.get("role") == "superuser")
        }
        if len(filtered_contexts) != len(remaining_contexts):
            _save_tab_auth_contexts(request, filtered_contexts)
        logout(request)
        return _add_no_store(redirect(login_url))

    if current_tab_id:
        _clear_custom_session(request)
    else:
        _clear_custom_session(request, clear_all=True)
        logout(request)

    return _add_no_store(redirect(login_url))


# ================================
# CUSTOMER SIGNUP
# ================================

def customer_signup(request):
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        email = (request.POST.get("email") or "").strip()
        phone = (request.POST.get("phone") or "").strip()
        password = request.POST.get("password") or ""

        try:
            validate_password(password)
        except ValidationError as exc:
            return render(
                request,
                "accounts/customer_signup.html",
                {
                    "error": " ".join(exc.messages),
                    "form_data": request.POST,
                },
            )

        if Customer.objects.filter(email=email).exists():
            return render(
                request,
                "accounts/customer_signup.html",
                {
                    "error": "A customer account with this email already exists.",
                    "form_data": request.POST,
                },
            )

        customer = Customer.objects.create(
            name=name,
            email=email,
            phone=phone,
            password_hash=hash_account_password(password),
            status="pending",
        )

        return render(
            request,
            "accounts/signup_success.html",
            {
                "account_type": "Customer",
                "license_number": customer.license_number,
            },
        )

    return render(request, "accounts/customer_signup.html")


# ================================
# VENDOR SIGNUP
# ================================

def vendor_signup(request):
    if request.method == "POST":
        business_name = (request.POST.get("business_name") or "").strip()
        owner_name = (request.POST.get("owner_name") or "").strip()
        email = (request.POST.get("email") or "").strip()
        phone = (request.POST.get("phone") or "").strip()
        subscription_id = (request.POST.get("subscription_id") or "").strip()
        password = request.POST.get("password") or ""

        try:
            validate_password(password)
        except ValidationError as exc:
            return render(
                request,
                "accounts/vendor_signup.html",
                {
                    "error": " ".join(exc.messages),
                    "form_data": request.POST,
                },
            )

        if Vendor.objects.filter(email=email).exists():
            return render(
                request,
                "accounts/vendor_signup.html",
                {
                    "error": "A vendor account with this email already exists.",
                    "form_data": request.POST,
                },
            )

        vendor = Vendor.objects.create(
            business_name=business_name,
            owner_name=owner_name,
            email=email,
            phone=phone,
            subscription_id=subscription_id,
            password_hash=hash_account_password(password),
            status="pending",
        )

        return render(
            request,
            "accounts/signup_success.html",
            {
                "account_type": "Vendor",
                "license_number": vendor.license_number,
            },
        )

    return render(request, "accounts/vendor_signup.html")


@_role_required("customer", "vendor", "superuser")
def access_denied_view(request):
    auth_context = request.auth_context
    next_url = _get_safe_next_url(request)
    status_message = pop_auth_status_message(request)

    return render(
        request,
        "accounts/access_denied.html",
        {
            "status_message": status_message,
            "dashboard_url": _build_authenticated_home_url(request, auth_context),
            "next_url": next_url,
            "current_tab_id": _get_request_tab_id(request),
        },
    )


def welcome_view(request):
    auth_context = _get_active_auth_context(request)

    if auth_context["role"] == "customer":
        customer = auth_context["customer"]
        if _customer_has_saved_plan(customer):
            request.session["customer_plan_locked"] = True
            request.session.modified = True
            return redirect(_build_route_with_current_tab(request, "customer_plan_success"))
        return redirect(_build_route_with_current_tab(request, "customer_page"))
    if auth_context["role"] == "vendor":
        return redirect(_build_route_with_current_tab(request, "vendor_page"))
    if auth_context["is_superuser"]:
        return redirect(_build_route_with_current_tab(request, "superuser_dashboard"))

    return redirect(_build_route_with_current_tab(request, "login"))


def customer_page(request):
    auth_context = _get_active_auth_context(request)

    if auth_context["role"] and auth_context["role"] != "customer":
        return _redirect_access_denied(request, auth_context)

    customer = auth_context["customer"]
    existing_plan = customer.wedding_plan if customer and _customer_has_saved_plan(customer) else None

    if customer and existing_plan:
        request.session["customer_plan_locked"] = True
        request.session.modified = True

    if request.method == "GET" and customer and existing_plan:
        return redirect(_build_route_with_current_tab(request, "customer_plan_success"))

    planner_read_only = customer is None
    selected_category = request.GET.get("category", "all")
    stories = CustomerStory.objects.all()
    if selected_category != "all":
        stories = stories.filter(category=selected_category)

    success_message = None
    error_message = None
    selected_wedding_date = existing_plan.wedding_date if existing_plan else None
    selected_wedding_dates = [
        parsed_date
        for parsed_date in (
            _parse_iso_date(raw_value)
            for raw_value in (existing_plan.selected_wedding_dates_list if existing_plan else [])
        )
        if parsed_date
    ]
    if not selected_wedding_dates and selected_wedding_date:
        selected_wedding_dates = [selected_wedding_date]
    selected_events = _split_values(existing_plan.wedding_events) if existing_plan else []
    selected_venue_requirements = _split_values(existing_plan.venue_requirements) if existing_plan else []
    selected_cuisines = _split_values(existing_plan.cuisine_preferences) if existing_plan else []
    selected_vendor_requirements = _split_values(existing_plan.vendor_requirements) if existing_plan else []
    selected_style_themes = _split_values(existing_plan.style_themes) if existing_plan else []

    if request.method == "POST":
        raw_selected_wedding_dates = (request.POST.get("selected_wedding_dates") or "").strip()
        selected_wedding_dates = _parse_iso_date_list(raw_selected_wedding_dates)
        if not selected_wedding_dates:
            fallback_single_date = _parse_iso_date((request.POST.get("wedding_date") or "").strip())
            if fallback_single_date:
                selected_wedding_dates = [fallback_single_date]
        selected_wedding_date = selected_wedding_dates[0] if selected_wedding_dates else None
        if not customer:
            error_message = "Only logged-in customers can save a wedding plan."
        else:
            wedding_date = selected_wedding_date
            location = request.POST.get("location")
            wedding_type = request.POST.get("wedding_type")
            number_of_guests = request.POST.get("number_of_guests")
            number_of_event_days = request.POST.get("number_of_event_days")
            selected_events = request.POST.getlist("wedding_events")
            selected_venue_requirements = request.POST.getlist("venue_requirements")
            custom_venue = request.POST.get("custom_venue")
            special_requirements = request.POST.get("special_requirements")
            room_requirements = request.POST.get("room_requirements")
            food_preference = request.POST.get("food_preference")
            selected_cuisines = request.POST.getlist("cuisine_preferences")
            service_type = request.POST.get("service_type")
            selected_vendor_requirements = request.POST.getlist("vendor_requirements")
            selected_style_themes = request.POST.getlist("style_themes")

            if raw_selected_wedding_dates and not selected_wedding_dates:
                error_message = "Please select valid wedding dates from the Indian calendar."
            elif not selected_wedding_dates:
                error_message = "Please select at least one wedding date from the Indian calendar."
            elif all([
                wedding_date,
                location,
                wedding_type,
                number_of_guests,
                number_of_event_days,
                room_requirements,
                food_preference,
                service_type,
                selected_events,
                selected_venue_requirements,
                selected_cuisines,
                selected_vendor_requirements,
                selected_style_themes,
            ]):
                if "custom" in selected_venue_requirements and not custom_venue:
                    error_message = "Please enter a custom venue when Custom Venue is selected."
                else:
                    plan, _ = WeddingPlan.objects.update_or_create(
                        customer=customer,
                        defaults={
                            "wedding_date": wedding_date,
                            "selected_wedding_dates": ",".join(
                                selected_date.isoformat() for selected_date in selected_wedding_dates
                            ),
                            "location": location,
                            "wedding_type": wedding_type,
                            "number_of_guests": number_of_guests,
                            "number_of_event_days": number_of_event_days,
                            "wedding_events": _join_values(selected_events),
                            "venue_requirements": _join_values(selected_venue_requirements),
                            "custom_venue": custom_venue or "",
                            "special_requirements": special_requirements or "",
                            "room_requirements": room_requirements,
                            "food_preference": food_preference,
                            "cuisine_preferences": _join_values(selected_cuisines),
                            "service_type": service_type,
                            "vendor_requirements": _join_values(selected_vendor_requirements),
                            "style_themes": _join_values(selected_style_themes),
                        },
                    )
                    existing_plan = plan
                    request.session["customer_plan_locked"] = True
                    request.session.modified = True
                    return redirect(_build_route_with_current_tab(request, "customer_plan_success"))
            else:
                error_message = "Please complete all required wedding planning details."

    festival_reference_date = selected_wedding_date or date.today()

    response = render(
        request,
        "accounts/customer_page.html",
        {
            "name": customer.name if customer else "",
            "customer_email": customer.email if customer else "",
            "is_logged_in": customer is not None,
            "is_superuser": False,
            "stories": stories,
            "selected_category": selected_category,
            "story_categories": STORY_CATEGORY_CHOICES,
            "venue_type_choices": VENUE_TYPE_CHOICES,
            "wedding_type_choices": WEDDING_TYPE_CHOICES,
            "guest_count_choices": GUEST_COUNT_CHOICES,
            "event_day_choices": EVENT_DAY_CHOICES,
            "wedding_event_choices": WEDDING_EVENT_CHOICES,
            "venue_requirement_choices": VENUE_REQUIREMENT_CHOICES,
            "room_requirement_choices": ROOM_REQUIREMENT_CHOICES,
            "food_preference_choices": FOOD_PREFERENCE_CHOICES,
            "cuisine_preference_choices": CUISINE_PREFERENCE_CHOICES,
            "service_type_choices": SERVICE_TYPE_CHOICES,
            "vendor_requirement_choices": VENDOR_REQUIREMENT_CHOICES,
            "style_theme_choices": STYLE_THEME_CHOICES,
            "existing_plan": existing_plan,
            "selected_events": selected_events,
            "selected_venue_requirements": selected_venue_requirements,
            "selected_cuisines": selected_cuisines,
            "selected_vendor_requirements": selected_vendor_requirements,
            "selected_style_themes": selected_style_themes,
            "planner_read_only": planner_read_only,
            "success_message": success_message,
            "error_message": error_message,
            "selected_wedding_date": selected_wedding_date.isoformat() if selected_wedding_date else "",
            "selected_wedding_date_display": selected_wedding_date.strftime("%d %b %Y") if selected_wedding_date else "",
            "selected_wedding_dates": ",".join(selected_date.isoformat() for selected_date in selected_wedding_dates),
            "selected_wedding_dates_display": [
                selected_date.strftime("%d %b %Y") for selected_date in selected_wedding_dates
            ],
            "festival_month_choices": [
                (month_number, calendar.month_name[month_number])
                for month_number in range(1, 13)
            ],
            "festival_year_choices": [date.today().year, date.today().year + 1],
            "festival_default_month": festival_reference_date.month,
            "festival_default_year": festival_reference_date.year,
            "festival_default_month_label": calendar.month_name[festival_reference_date.month],
            "search_read_only": customer is None,
            "vendor_match_selected_date": selected_wedding_date.isoformat() if selected_wedding_date else "",
            "current_tab_id": _get_request_tab_id(request),
            "cloud_frames": [f"images/cloud/{i:04d}.webp" for i in range(173)],
            **_build_support_chat_widget_context(request, customer),
        },
    )
    return _add_no_store(response)


@require_GET
def customer_festival_calendar(request):
    auth_context = _get_active_auth_context(request)
    if auth_context["role"] != "customer":
        return JsonResponse({"error": "Customer login required."}, status=403)

    try:
        year = int(request.GET.get("year", "0"))
        month = int(request.GET.get("month", "0"))
    except ValueError:
        return JsonResponse({"error": "Month and year must be valid numbers."}, status=400)

    if year < 2020 or year > 2035:
        return JsonResponse({"error": "Please choose a year between 2020 and 2035."}, status=400)

    try:
        payload = get_google_india_holidays_month(year, month)
    except GoogleHolidayCalendarError as exc:
        return JsonResponse({"error": str(exc)}, status=502)

    return JsonResponse(payload)


@_role_required("customer")
def customer_plan_success(request):
    auth_context = request.auth_context
    customer = auth_context["customer"]
    if not customer:
        return redirect(_build_route_with_current_tab(request, "customer_page"))

    plan = WeddingPlan.objects.select_related("customer").filter(customer=customer).first()
    if not plan:
        return redirect(_build_route_with_current_tab(request, "customer_page"))

    request.session["customer_plan_locked"] = True
    request.session.modified = True
    matched_venues, matched_vendor_count = _build_vendor_match_results(plan.wedding_date)

    return render(
        request,
        "accounts/customer_plan_success.html",
        {
            "name": customer.name,
            "plan": plan,
            "matched_venues": matched_venues,
            "matched_photos": matched_venues,
            "matched_vendor_count": matched_vendor_count,
            "current_tab_id": _get_request_tab_id(request),
            **_build_customer_countdown_context(plan),
            **_build_support_chat_widget_context(request, customer),
        },
    )


@_role_required("customer")
def customer_budget_calculator(request):
    auth_context = request.auth_context
    customer = auth_context["customer"]
    if not customer:
        return redirect(_build_route_with_current_tab(request, "customer_page"))

    plan = WeddingPlan.objects.select_related("customer").filter(customer=customer).first()
    if not plan:
        return redirect(_build_route_with_current_tab(request, "customer_page"))

    request.session["customer_plan_locked"] = True
    request.session.modified = True

    return render(
        request,
        "accounts/customer_budget_calculator.html",
        {
            "name": customer.name,
            "plan": plan,
            "current_tab_id": _get_request_tab_id(request),
            **_build_support_chat_widget_context(request, customer),
        },
    )


@_role_required("customer")
def customer_checklist(request):
    auth_context = request.auth_context
    customer = auth_context["customer"]
    if not customer:
        return redirect(_build_route_with_current_tab(request, "customer_page"))

    plan = WeddingPlan.objects.select_related("customer").filter(customer=customer).first()
    if not plan:
        return redirect(_build_route_with_current_tab(request, "customer_page"))

    request.session["customer_plan_locked"] = True
    request.session.modified = True

    return render(
        request,
        "accounts/customer_checklist.html",
        {
            "name": customer.name,
            "plan": plan,
            "current_tab_id": _get_request_tab_id(request),
            **_build_support_chat_widget_context(request, customer),
        },
    )


@_role_required("customer")
def customer_countdown(request):
    auth_context = request.auth_context
    customer = auth_context["customer"]
    if not customer:
        return redirect(_build_route_with_current_tab(request, "customer_page"))

    plan = WeddingPlan.objects.select_related("customer").filter(customer=customer).first()
    if plan:
        request.session["customer_plan_locked"] = True
        request.session.modified = True

    return render(
        request,
        "accounts/customer_countdown.html",
        {
            "name": customer.name,
            "customer": customer,
            "plan": plan,
            "dashboard_url": _build_route_with_current_tab(
                request,
                "customer_plan_success" if plan else "customer_page",
            ),
            "current_tab_id": _get_request_tab_id(request),
            **_build_customer_countdown_context(plan),
            **_build_support_chat_widget_context(request, customer),
        },
    )


@_role_required("customer")
def customer_vendor_match_search(request):
    if request.method != "POST":
        return redirect(_build_route_with_current_tab(request, "customer_page"))

    auth_context = request.auth_context
    selected_date = _parse_iso_date((request.POST.get("selected_date") or "").strip())
    if not selected_date:
        return redirect(_build_route_with_current_tab(request, "customer_vendor_matches"))

    customer = auth_context["customer"]
    if customer:
        CustomerBooking.objects.create(
            customer=customer,
            selected_date=selected_date,
        )

    return redirect(
        _build_route_with_current_tab(
            request,
            "customer_vendor_matches",
            {"selected_date": selected_date.isoformat()},
        )
    )


@require_GET
@_role_required("customer")
def customer_vendor_matches(request):
    auth_context = request.auth_context
    customer = auth_context["customer"]
    selected_date = _parse_iso_date((request.GET.get("selected_date") or "").strip())
    matched_venues, matched_vendor_count = _build_vendor_match_results(selected_date)
    error_message = None

    if request.GET.get("selected_date") and not selected_date:
        error_message = "Please choose a valid date to search available venues."
    elif not selected_date:
        error_message = "Select a date to see venue photos from available vendors."

    return render(
        request,
        "accounts/customer_match_results.html",
        {
            "name": customer.name if customer else request.user.username,
            "is_superuser": False,
            "selected_date": selected_date.isoformat() if selected_date else "",
            "selected_date_display": selected_date.strftime("%d %b %Y") if selected_date else "",
            "matched_venues": matched_venues,
            "matched_photos": matched_venues,
            "matched_vendor_count": matched_vendor_count,
            "error_message": error_message,
            "search_read_only": customer is None,
            "vendor_match_selected_date": selected_date.isoformat() if selected_date else "",
            "current_tab_id": _get_request_tab_id(request),
            **_build_support_chat_widget_context(request, customer),
        },
    )


@require_GET
@_role_required("customer")
def customer_vendor_gallery(request, vendor_id):
    raw_selected_date = (request.GET.get("selected_date") or "").strip()
    selected_date = _parse_iso_date(raw_selected_date)
    if raw_selected_date and not selected_date:
        raise Http404("Venue album not found.")

    vendor = get_object_or_404(Vendor, pk=vendor_id, status="active")
    if selected_date and not VendorAvailability.objects.filter(
        vendor=vendor,
        available_date=selected_date,
    ).exists():
        raise Http404("Venue album not found.")

    venue_photos = list(vendor.photos.exclude(image="").order_by("uploaded_at", "pk"))
    if not venue_photos:
        raise Http404("Venue album not found.")

    return render(
        request,
        "accounts/customer_vendor_gallery.html",
        {
            "venue_photos": venue_photos,
            "gallery_return_url": _build_route_with_current_tab(
                request,
                "customer_vendor_matches",
                {"selected_date": selected_date.isoformat() if selected_date else ""},
            ),
            "current_tab_id": _get_request_tab_id(request),
        },
    )


@_role_required("customer")
def gifting_products(request):
    auth_context = request.auth_context
    customer = auth_context["customer"]
    products = GiftingProduct.objects.filter(is_active=True).prefetch_related("catalog_images").order_by("name")

    return render(
        request,
        "accounts/gifting_products.html",
        {
            "name": customer.name,
            "customer_email": customer.email,
            "products": products,
            "current_tab_id": _get_request_tab_id(request),
            **_build_support_chat_widget_context(request, customer),
        },
    )


def _build_gifting_product_image_context(product):
    product_images = [
        {
            "id": product_image.pk,
            "url": product_image.image.url,
            "alt": product_image.alt_text or product.name,
            "is_preview": product_image.is_customization_preview,
        }
        for product_image in product.catalog_images.all()
    ]

    if not product_images and product.image:
        product_images.append(
            {
                "id": "legacy",
                "url": product.image.url,
                "alt": product.name,
                "is_preview": True,
            }
        )

    if product_images and not any(image["is_preview"] for image in product_images):
        product_images[0]["is_preview"] = True

    preview_image = next((image for image in product_images if image["is_preview"]), None)
    return product_images, preview_image


@_role_required("customer")
def gifting_product_customize(request, product_id):
    auth_context = request.auth_context
    customer = auth_context["customer"]
    product = get_object_or_404(
        GiftingProduct.objects.prefetch_related("catalog_images"),
        pk=product_id,
        is_active=True,
    )
    saved_customization = None

    if request.method == "POST":
        form = GiftingCustomizationForm(request.POST, request.FILES, product=product)
        if form.is_valid():
            customization = form.save(commit=False)
            customization.customer = customer
            customization.product = product
            customization.save()
            messages.success(request, f"{product.name} customization was added with quantity {customization.quantity}.")
            return redirect(
                _build_route_with_current_tab(
                    request,
                    "gifting_product_customize",
                    {"saved": customization.pk},
                )
            )
    else:
        saved_id = request.GET.get("saved")
        if saved_id:
            saved_customization = GiftingCustomization.objects.filter(
                pk=saved_id,
                customer=customer,
                product=product,
            ).first()
        form = GiftingCustomizationForm(product=product, instance=saved_customization)

    product_images, preview_image = _build_gifting_product_image_context(product)

    return render(
        request,
        "accounts/gifting_customize.html",
        {
            "name": customer.name,
            "customer_email": customer.email,
            "product": product,
            "product_images": product_images,
            "preview_image": preview_image,
            "form": form,
            "saved_customization": saved_customization,
            "current_tab_id": _get_request_tab_id(request),
            **_build_support_chat_widget_context(request, customer),
        },
    )


def _require_customer_support_json(request):
    auth_context = _get_active_auth_context(request)
    customer = auth_context["customer"]
    if auth_context["role"] != "customer" or customer is None:
        return auth_context, None, _json_auth_error(
            request,
            auth_context,
            "Customer login required.",
        )
    return auth_context, customer, None


def _require_vendor_support_json(request):
    auth_context = _get_active_auth_context(request)
    vendor = auth_context["vendor"]
    if auth_context["role"] != "vendor" or vendor is None:
        return auth_context, None, _json_auth_error(
            request,
            auth_context,
            "Vendor login required.",
        )
    return auth_context, vendor, None


def _require_superadmin_support_json(request):
    auth_context = _get_active_auth_context(request)
    if auth_context["role"] != "superuser" or not auth_context["is_superuser"]:
        return auth_context, None, _json_auth_error(
            request,
            auth_context,
            "Superadmin access required.",
        )
    return auth_context, request.user, None


@require_GET
def support_chat_history(request):
    auth_context, customer, error_response = _require_customer_support_json(request)
    if error_response:
        return error_response

    payload = build_customer_chat_payload(customer)
    payload["online"] = get_support_presence_state()
    payload["role"] = auth_context["role"]
    return JsonResponse(payload)


@require_http_methods(["POST"])
def support_chat_send(request):
    _, customer, error_response = _require_customer_support_json(request)
    if error_response:
        return error_response

    try:
        conversation = get_or_create_customer_conversation(customer)
        message = post_support_message(
            conversation,
            sender_role=SUPPORT_CUSTOMER_ROLE,
            sender_customer=customer,
            body=request.POST.get("message", ""),
            attachments=request.FILES.getlist("attachments"),
        )
    except SupportChatError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    payload = build_customer_chat_payload(customer)
    publish_support_message_created(message)
    return JsonResponse(
        {
            "conversation": payload["conversation"],
            "message": payload["messages"][-1],
            "unread_count": payload["unread_count"],
        },
        status=201,
    )


@require_http_methods(["POST"])
def support_chat_mark_read(request):
    _, customer, error_response = _require_customer_support_json(request)
    if error_response:
        return error_response

    conversation = get_or_create_customer_conversation(customer)
    updated_count = mark_conversation_read(
        conversation,
        viewer_role=SUPPORT_CUSTOMER_ROLE,
        customer=customer,
    )
    publish_support_messages_read(
        conversation,
        reader_role=SUPPORT_CUSTOMER_ROLE,
    )
    return JsonResponse(
        {
            "updated_count": updated_count,
            "unread_count": get_customer_unread_count(customer),
        }
    )


@require_GET
def vendor_support_chat_history(request):
    auth_context, vendor, error_response = _require_vendor_support_json(request)
    if error_response:
        return error_response

    payload = build_vendor_chat_payload(vendor)
    payload["online"] = get_support_presence_state()
    payload["role"] = auth_context["role"]
    return JsonResponse(payload)


@require_http_methods(["POST"])
def vendor_support_chat_send(request):
    _, vendor, error_response = _require_vendor_support_json(request)
    if error_response:
        return error_response

    try:
        conversation = get_or_create_vendor_conversation(vendor)
        message = post_support_message(
            conversation,
            sender_role=SUPPORT_VENDOR_ROLE,
            sender_vendor=vendor,
            body=request.POST.get("message", ""),
            attachments=request.FILES.getlist("attachments"),
        )
    except SupportChatError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    payload = build_vendor_chat_payload(vendor)
    publish_support_message_created(message)
    return JsonResponse(
        {
            "conversation": payload["conversation"],
            "message": payload["messages"][-1],
            "unread_count": payload["unread_count"],
        },
        status=201,
    )


@require_http_methods(["POST"])
def vendor_support_chat_mark_read(request):
    _, vendor, error_response = _require_vendor_support_json(request)
    if error_response:
        return error_response

    conversation = get_or_create_vendor_conversation(vendor)
    updated_count = mark_conversation_read(
        conversation,
        viewer_role=SUPPORT_VENDOR_ROLE,
        vendor=vendor,
    )
    publish_support_messages_read(
        conversation,
        reader_role=SUPPORT_VENDOR_ROLE,
    )
    return JsonResponse(
        {
            "updated_count": updated_count,
            "unread_count": get_vendor_unread_count(vendor),
        }
    )


@require_GET
def support_admin_conversation_list(request):
    _, admin_user, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    payload = build_admin_chat_payload(search_query=request.GET.get("q", ""))
    payload["online"] = bool(admin_user and admin_user.is_superuser)
    return JsonResponse(payload)


@require_GET
def support_admin_conversation_detail(request, conversation_id):
    _, _, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    conversation = get_admin_conversation(conversation_id)
    if conversation is None:
        return JsonResponse({"error": "Conversation not found."}, status=404)

    payload = serialize_admin_conversation_detail(conversation)
    return JsonResponse(payload)


@require_GET
def support_admin_notifications(request):
    _, admin_user, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    return JsonResponse(build_admin_notification_payload(admin_user))


@require_http_methods(["POST"])
def support_admin_notification_mark(request, notification_id):
    _, admin_user, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    raw_is_read = (request.POST.get("is_read") or "1").strip().lower()
    is_read = raw_is_read not in {"0", "false", "no", "unread"}
    notification = mark_admin_notification_read(
        admin_user,
        notification_id,
        is_read=is_read,
    )
    if notification is None:
        return JsonResponse({"error": "Notification not found."}, status=404)

    return JsonResponse(build_admin_notification_payload(admin_user))


@require_http_methods(["POST"])
def support_admin_notifications_mark_all(request):
    _, admin_user, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    updated_count = mark_all_admin_notifications_read(admin_user)
    payload = build_admin_notification_payload(admin_user)
    payload["updated_count"] = updated_count
    return JsonResponse(payload)


@require_http_methods(["POST"])
def support_admin_conversation_send(request, conversation_id):
    _, admin_user, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    conversation = get_admin_conversation(conversation_id)
    if conversation is None:
        return JsonResponse({"error": "Conversation not found."}, status=404)

    try:
        message = post_support_message(
            conversation,
            sender_role=SUPPORT_SUPERADMIN_ROLE,
            sender_admin=admin_user,
            body=request.POST.get("message", ""),
            attachments=request.FILES.getlist("attachments"),
        )
    except SupportChatError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    payload = serialize_admin_conversation_detail(conversation)
    publish_support_message_created(message)
    return JsonResponse(
        {
            "conversation": payload,
            "message": payload["messages"][-1],
            "unread_count": get_admin_unread_count(SUPPORT_CUSTOMER_ROLE),
        },
        status=201,
    )


@require_http_methods(["POST"])
def support_admin_conversation_mark_read(request, conversation_id):
    _, admin_user, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    conversation = get_admin_conversation(conversation_id)
    if conversation is None:
        return JsonResponse({"error": "Conversation not found."}, status=404)

    updated_count = mark_conversation_read(
        conversation,
        viewer_role=SUPPORT_SUPERADMIN_ROLE,
        admin_user=admin_user,
    )
    mark_admin_conversation_notifications_read(admin_user, conversation)
    publish_support_messages_read(
        conversation,
        reader_role=SUPPORT_SUPERADMIN_ROLE,
    )
    return JsonResponse(
        {
            "updated_count": updated_count,
            "unread_count": get_admin_unread_count(SUPPORT_CUSTOMER_ROLE),
        }
    )


@require_GET
def vendor_support_admin_conversation_list(request):
    _, admin_user, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    payload = build_admin_chat_payload(
        search_query=request.GET.get("q", ""),
        actor_role=SUPPORT_VENDOR_ROLE,
    )
    payload["online"] = bool(admin_user and admin_user.is_superuser)
    return JsonResponse(payload)


@require_GET
def vendor_support_admin_conversation_detail(request, conversation_id):
    _, _, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    conversation = get_admin_conversation(conversation_id, actor_role=SUPPORT_VENDOR_ROLE)
    if conversation is None:
        return JsonResponse({"error": "Conversation not found."}, status=404)

    payload = serialize_admin_conversation_detail(conversation)
    return JsonResponse(payload)


@require_http_methods(["POST"])
def vendor_support_admin_conversation_send(request, conversation_id):
    _, admin_user, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    conversation = get_admin_conversation(conversation_id, actor_role=SUPPORT_VENDOR_ROLE)
    if conversation is None:
        return JsonResponse({"error": "Conversation not found."}, status=404)

    try:
        message = post_support_message(
            conversation,
            sender_role=SUPPORT_SUPERADMIN_ROLE,
            sender_admin=admin_user,
            body=request.POST.get("message", ""),
            attachments=request.FILES.getlist("attachments"),
        )
    except SupportChatError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    payload = serialize_admin_conversation_detail(conversation)
    publish_support_message_created(message)
    return JsonResponse(
        {
            "conversation": payload,
            "message": payload["messages"][-1],
            "unread_count": get_admin_unread_count(SUPPORT_VENDOR_ROLE),
        },
        status=201,
    )


@require_http_methods(["POST"])
def vendor_support_admin_conversation_mark_read(request, conversation_id):
    _, admin_user, error_response = _require_superadmin_support_json(request)
    if error_response:
        return error_response

    conversation = get_admin_conversation(conversation_id, actor_role=SUPPORT_VENDOR_ROLE)
    if conversation is None:
        return JsonResponse({"error": "Conversation not found."}, status=404)

    updated_count = mark_conversation_read(
        conversation,
        viewer_role=SUPPORT_SUPERADMIN_ROLE,
        admin_user=admin_user,
    )
    publish_support_messages_read(
        conversation,
        reader_role=SUPPORT_SUPERADMIN_ROLE,
    )
    return JsonResponse(
        {
            "updated_count": updated_count,
            "unread_count": get_admin_unread_count(SUPPORT_VENDOR_ROLE),
        }
    )


@require_GET
def support_message_attachment_download(request, attachment_id):
    auth_context = _get_active_auth_context(request)
    attachment = (
        SupportMessageAttachment.objects.select_related(
            "message__conversation__customer",
            "message__conversation__vendor",
        )
        .filter(pk=attachment_id)
        .first()
    )
    if attachment is None:
        raise Http404("Attachment not found.")

    conversation = attachment.message.conversation
    customer = auth_context["customer"]
    vendor = auth_context["vendor"]
    is_customer_owner = (
        auth_context["role"] == "customer"
        and customer is not None
        and conversation.customer_id == customer.pk
    )
    is_vendor_owner = (
        auth_context["role"] == "vendor"
        and vendor is not None
        and conversation.vendor_id == vendor.pk
    )
    is_superadmin = auth_context["role"] == "superuser" and auth_context["is_superuser"]
    if not is_customer_owner and not is_vendor_owner and not is_superadmin:
        return _json_auth_error(
            request,
            auth_context,
            "You do not have permission to view this attachment.",
            status=403,
        )

    if not attachment.file:
        raise Http404("Attachment file not found.")

    response = FileResponse(
        attachment.file.open("rb"),
        as_attachment=False,
        filename=attachment.original_name,
        content_type=attachment.content_type or "application/octet-stream",
    )
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@_role_required("vendor")
def vendor_page(request):
    auth_context = request.auth_context
    vendor = auth_context["vendor"]
    success_message = None
    error_message = None
    calendar_year, calendar_month, selected_calendar_date, selected_calendar_dates = _resolve_vendor_calendar_state(request)
    event_form_mode = "create"
    event_form_id = ""
    event_form_title = ""
    event_form_details = ""

    if request.method == "POST":
        if not vendor:
            error_message = "Only logged-in vendors can manage dashboard content."
        else:
            action = request.POST.get("vendor_action") or request.POST.get("vendor_photo_action") or "upload_photos"

            if action in {"delete_photo", "delete"}:
                photo_id = request.POST.get("photo_id")
                photo = vendor.photos.filter(pk=photo_id).first()
                if not photo:
                    error_message = "That photo could not be found or you do not have permission to delete it."
                else:
                    photo_name = photo.image.name
                    photo.image.delete(save=False)
                    photo.delete()
                    success_message = f"Photo {photo_name.rsplit('/', 1)[-1]} was deleted permanently."
            elif action == "toggle_availability":
                if not selected_calendar_dates:
                    error_message = "Please choose at least one valid date from the vendor calendar."
                else:
                    availability_map = {
                        availability.available_date: availability
                        for availability in vendor.availability_dates.filter(
                            available_date__in=selected_calendar_dates
                        )
                    }
                    all_selected_are_available = len(availability_map) == len(selected_calendar_dates)

                    if all_selected_are_available:
                        vendor.availability_dates.filter(
                            available_date__in=selected_calendar_dates
                        ).delete()
                        success_message = (
                            f"Availability removed for {len(selected_calendar_dates)} selected "
                            f"date{'s' if len(selected_calendar_dates) != 1 else ''}."
                        )
                    else:
                        VendorAvailability.objects.bulk_create(
                            [
                                VendorAvailability(vendor=vendor, available_date=selected_day)
                                for selected_day in selected_calendar_dates
                                if selected_day not in availability_map
                            ]
                        )
                        success_message = (
                            f"Availability added for {len(selected_calendar_dates)} selected "
                            f"date{'s' if len(selected_calendar_dates) != 1 else ''}."
                        )
            elif action == "save_event":
                event_title = (request.POST.get("event_title") or "").strip()
                event_details = (request.POST.get("event_details") or "").strip()
                event_id = (request.POST.get("event_id") or "").strip()
                event_form_mode = "edit" if event_id else "create"
                event_form_id = event_id
                event_form_title = event_title
                event_form_details = event_details

                if not selected_calendar_date:
                    error_message = "Please choose a valid date from the vendor calendar."
                elif not event_title:
                    error_message = "Please enter an event title before saving."
                elif event_id:
                    event = vendor.calendar_events.filter(pk=event_id).first()
                    if not event:
                        error_message = "That event could not be found or you do not have permission to edit it."
                    else:
                        event.event_date = selected_calendar_date
                        event.title = event_title
                        event.details = event_details
                        event.save(update_fields=["event_date", "title", "details", "updated_at"])
                        success_message = f"Event {event.title} was updated for {selected_calendar_date.strftime('%d %b %Y')}."
                        event_form_mode = "create"
                        event_form_id = ""
                        event_form_title = ""
                        event_form_details = ""
                else:
                    VendorCalendarEvent.objects.create(
                        vendor=vendor,
                        event_date=selected_calendar_date,
                        title=event_title,
                        details=event_details,
                    )
                    success_message = f"Event {event_title} was added for {selected_calendar_date.strftime('%d %b %Y')}."
                    event_form_title = ""
                    event_form_details = ""
            elif action == "delete_event":
                event_id = request.POST.get("event_id")
                event = vendor.calendar_events.filter(pk=event_id).first()
                if not event:
                    error_message = "That event could not be found or you do not have permission to delete it."
                else:
                    selected_calendar_date = event.event_date
                    event_title = event.title
                    event.delete()
                    success_message = f"Event {event_title} was removed from {selected_calendar_date.strftime('%d %b %Y')}."
            else:
                uploaded_files = request.FILES.getlist("photos")
                valid_files = [uploaded_file for uploaded_file in uploaded_files if uploaded_file]

                if not valid_files:
                    error_message = "Please choose at least one photo to upload."
                else:
                    for uploaded_file in valid_files:
                        VendorPhoto.objects.create(
                            vendor=vendor,
                            image=uploaded_file,
                        )
                    success_message = f"{len(valid_files)} photo{'s' if len(valid_files) != 1 else ''} uploaded successfully."
    elif vendor:
        edit_event_id = (request.GET.get("edit_event") or "").strip()
        if edit_event_id:
            edit_event = vendor.calendar_events.filter(pk=edit_event_id).first()
            if edit_event and edit_event.event_date == selected_calendar_date:
                event_form_mode = "edit"
                event_form_id = str(edit_event.pk)
                event_form_title = edit_event.title
                event_form_details = edit_event.details

    vendor_photos = vendor.photos.all() if vendor else []

    return render(
        request,
        "accounts/vendor_page.html",
        {
            "name": vendor.owner_name if vendor else request.user.username,
            "is_superuser": False,
            "vendor": vendor,
            "vendor_photos": vendor_photos,
            "success_message": success_message,
            "error_message": error_message,
            "current_tab_id": _get_request_tab_id(request),
            **_build_vendor_calendar_context(
                vendor,
                calendar_year,
                calendar_month,
                selected_calendar_date,
                selected_calendar_dates,
                event_form_mode=event_form_mode,
                event_form_event_id=event_form_id,
                event_form_title=event_form_title,
                event_form_details=event_form_details,
            ),
            **_build_vendor_support_panel_context(request, vendor),
        },
    )


def _redirect_dashboard_with_anchor(request, anchor):
    tab_id = _get_request_tab_id(request)
    base_url = reverse("superuser_dashboard")
    if tab_id:
        return redirect(f"{base_url}?{urlencode({AUTH_TAB_PARAM: tab_id})}#{anchor}")
    return redirect(f"{base_url}#{anchor}")


DASHBOARD_COLLECTIONS = {
    "stories": {
        "query_param": "stories_q",
        "page_param": "stories_page",
        "anchor": "storiesSection",
        "page_size": 6,
    },
    "customers": {
        "query_param": "customers_q",
        "page_param": "customers_page",
        "anchor": "customersSection",
        "page_size": 10,
    },
    "vendors": {
        "query_param": "vendors_q",
        "page_param": "vendors_page",
        "anchor": "vendorsSection",
        "page_size": 10,
    },
    "products": {
        "query_param": "products_q",
        "page_param": "products_page",
        "anchor": "giftingProductsSection",
        "page_size": 10,
    },
    "plans": {
        "query_param": "plans_q",
        "page_param": "plans_page",
        "anchor": "plansSection",
        "page_size": 8,
    },
}


def _choice_values_matching_query(query, choices):
    normalized_query = query.lower()
    return [
        value
        for value, label in choices
        if normalized_query in value.lower() or normalized_query in label.lower()
    ]


def _with_searchable_id(queryset):
    return queryset.annotate(searchable_id=Cast("id", CharField()))


def _filter_customers_for_dashboard(queryset, query):
    if not query:
        return queryset

    status_values = _choice_values_matching_query(query, ACCESS_STATUS_CHOICES)
    return _with_searchable_id(queryset).filter(
        Q(searchable_id__icontains=query)
        | Q(name__icontains=query)
        | Q(email__icontains=query)
        | Q(phone__icontains=query)
        | Q(license_number__icontains=query)
        | Q(status__icontains=query)
        | Q(status__in=status_values)
    )


def _filter_vendors_for_dashboard(queryset, query):
    if not query:
        return queryset

    status_values = _choice_values_matching_query(query, ACCESS_STATUS_CHOICES)
    return _with_searchable_id(queryset).filter(
        Q(searchable_id__icontains=query)
        | Q(business_name__icontains=query)
        | Q(owner_name__icontains=query)
        | Q(email__icontains=query)
        | Q(phone__icontains=query)
        | Q(license_number__icontains=query)
        | Q(subscription_id__icontains=query)
        | Q(status__icontains=query)
        | Q(status__in=status_values)
    )


def _filter_stories_for_dashboard(queryset, query):
    if not query:
        return queryset

    category_values = _choice_values_matching_query(query, STORY_CATEGORY_CHOICES)
    return _with_searchable_id(queryset).filter(
        Q(searchable_id__icontains=query)
        | Q(title__icontains=query)
        | Q(description__icontains=query)
        | Q(customer_name__icontains=query)
        | Q(category__icontains=query)
        | Q(category__in=category_values)
    )


def _filter_products_for_dashboard(queryset, query):
    if not query:
        return queryset

    normalized_query = query.lower()
    active_status_aliases = ("active", "visible", "enabled", "shown", "available")
    hidden_status_aliases = ("hidden", "inactive", "disabled", "unavailable")
    product_filter = (
        Q(searchable_id__icontains=query)
        | Q(name__icontains=query)
        | Q(searchable_price__icontains=query)
        | Q(searchable_minimum_order_quantity__icontains=query)
        | Q(catalog_images__alt_text__icontains=query)
    )
    if len(normalized_query) > 1 and any(alias.startswith(normalized_query) for alias in active_status_aliases):
        product_filter |= Q(is_active=True)
    if len(normalized_query) > 1 and any(alias.startswith(normalized_query) for alias in hidden_status_aliases):
        product_filter |= Q(is_active=False)

    return _with_searchable_id(queryset).annotate(
        searchable_price=Cast("price", CharField()),
        searchable_minimum_order_quantity=Cast("minimum_order_quantity", CharField()),
    ).filter(product_filter).distinct()


def _filter_plans_for_dashboard(queryset, query):
    if not query:
        return queryset

    choice_values = []
    for choices in (
        WEDDING_TYPE_CHOICES,
        GUEST_COUNT_CHOICES,
        EVENT_DAY_CHOICES,
        WEDDING_EVENT_CHOICES,
        VENUE_REQUIREMENT_CHOICES,
        ROOM_REQUIREMENT_CHOICES,
        VENUE_TYPE_CHOICES,
        FOOD_PREFERENCE_CHOICES,
        CUISINE_PREFERENCE_CHOICES,
        SERVICE_TYPE_CHOICES,
        VENDOR_REQUIREMENT_CHOICES,
        STYLE_THEME_CHOICES,
    ):
        choice_values.extend(_choice_values_matching_query(query, choices))

    return queryset.annotate(
        searchable_id=Cast("id", CharField()),
        searchable_wedding_date=Cast("wedding_date", CharField()),
        searchable_budget=Cast("budget", CharField()),
        searchable_capacity=Cast("venue_capacity", CharField()),
    ).filter(
        Q(searchable_id__icontains=query)
        | Q(customer__name__icontains=query)
        | Q(customer__email__icontains=query)
        | Q(customer__phone__icontains=query)
        | Q(customer__license_number__icontains=query)
        | Q(searchable_wedding_date__icontains=query)
        | Q(selected_wedding_dates__icontains=query)
        | Q(location__icontains=query)
        | Q(wedding_type__icontains=query)
        | Q(wedding_type__in=choice_values)
        | Q(number_of_guests__icontains=query)
        | Q(number_of_guests__in=choice_values)
        | Q(number_of_event_days__icontains=query)
        | Q(number_of_event_days__in=choice_values)
        | Q(wedding_events__icontains=query)
        | Q(venue_requirements__icontains=query)
        | Q(custom_venue__icontains=query)
        | Q(special_requirements__icontains=query)
        | Q(room_requirements__icontains=query)
        | Q(room_requirements__in=choice_values)
        | Q(searchable_budget__icontains=query)
        | Q(venue_type__icontains=query)
        | Q(venue_type__in=choice_values)
        | Q(food_preference__icontains=query)
        | Q(food_preference__in=choice_values)
        | Q(cuisine_preferences__icontains=query)
        | Q(service_type__icontains=query)
        | Q(service_type__in=choice_values)
        | Q(vendor_requirements__icontains=query)
        | Q(style_themes__icontains=query)
        | Q(searchable_capacity__icontains=query)
    ).distinct()


def _dashboard_url_with_params(request, anchor, updates=None, remove=None):
    params = request.GET.copy()
    updates = updates or {}
    remove = remove or []
    for key in remove:
        params.pop(key, None)
    for key, value in updates.items():
        if value in ("", None):
            params.pop(key, None)
        else:
            params[key] = str(value)

    query = params.urlencode()
    url = reverse("superuser_dashboard")
    if query:
        url = f"{url}?{query}"
    return f"{url}#{anchor}"


def _build_pagination_links(request, page_obj, page_param, anchor):
    return [
        {
            "number": page_number,
            "url": (
                ""
                if page_number == "..."
                else _dashboard_url_with_params(request, anchor, {page_param: page_number})
            ),
            "is_current": page_number == page_obj.number,
            "is_gap": page_number == "...",
        }
        for page_number in page_obj.paginator.get_elided_page_range(
            page_obj.number,
            on_each_side=1,
            on_ends=1,
        )
    ]


def _build_dashboard_collection(request, key, queryset, filter_callback):
    config = DASHBOARD_COLLECTIONS[key]
    query_param = config["query_param"]
    page_param = config["page_param"]
    anchor = config["anchor"]
    search_query = (request.GET.get(query_param, "") or "").strip()
    filtered_queryset = filter_callback(queryset, search_query)
    paginator = Paginator(filtered_queryset, config["page_size"])
    page_obj = paginator.get_page(request.GET.get(page_param))

    return {
        "items": page_obj.object_list,
        "page": page_obj,
        "search_query": search_query,
        "result_count": paginator.count,
        "reset_url": _dashboard_url_with_params(
            request,
            anchor,
            remove=[query_param, page_param],
        ),
        "pagination_links": _build_pagination_links(request, page_obj, page_param, anchor),
    }


def _build_dashboard_context(
    request,
    customer_form=None,
    vendor_form=None,
    story_form=None,
    gifting_product_form=None,
    customer_form_mode="customer_create",
    vendor_form_mode="vendor_create",
    story_form_mode="story_create",
    gifting_product_form_mode="gifting_product_create",
    customer_form_record_id="",
    vendor_form_record_id="",
    story_form_record_id="",
    gifting_product_form_record_id="",
):
    customers = Customer.objects.order_by("-created_at")
    vendors = Vendor.objects.order_by("-created_at")
    stories = CustomerStory.objects.order_by("-created_at")
    plans = WeddingPlan.objects.select_related("customer").order_by("-updated_at")
    gifting_products = GiftingProduct.objects.prefetch_related("catalog_images").order_by("name", "-updated_at")
    story_collection = _build_dashboard_collection(
        request,
        "stories",
        stories,
        _filter_stories_for_dashboard,
    )
    customer_collection = _build_dashboard_collection(
        request,
        "customers",
        customers,
        _filter_customers_for_dashboard,
    )
    vendor_collection = _build_dashboard_collection(
        request,
        "vendors",
        vendors,
        _filter_vendors_for_dashboard,
    )
    product_collection = _build_dashboard_collection(
        request,
        "products",
        gifting_products,
        _filter_products_for_dashboard,
    )
    plan_collection = _build_dashboard_collection(
        request,
        "plans",
        plans,
        _filter_plans_for_dashboard,
    )

    if customer_form is None:
        customer_edit_id = request.GET.get("customer_edit")
        customer_instance = Customer.objects.filter(pk=customer_edit_id).first() if customer_edit_id else None
        if customer_instance:
            customer_form = CustomerDashboardForm(instance=customer_instance, prefix="customer")
            customer_form_mode = "customer_update"
            customer_form_record_id = customer_instance.pk
        else:
            customer_form = CustomerDashboardForm(prefix="customer")

    if vendor_form is None:
        vendor_edit_id = request.GET.get("vendor_edit")
        vendor_instance = Vendor.objects.filter(pk=vendor_edit_id).first() if vendor_edit_id else None
        if vendor_instance:
            vendor_form = VendorDashboardForm(instance=vendor_instance, prefix="vendor")
            vendor_form_mode = "vendor_update"
            vendor_form_record_id = vendor_instance.pk
        else:
            vendor_form = VendorDashboardForm(prefix="vendor")

    if story_form is None:
        story_edit_id = request.GET.get("story_edit")
        story_instance = CustomerStory.objects.filter(pk=story_edit_id).first() if story_edit_id else None
        if story_instance:
            story_form = CustomerStoryForm(instance=story_instance, prefix="story")
            story_form_mode = "story_update"
            story_form_record_id = story_instance.pk
        else:
            story_form = CustomerStoryForm(prefix="story")

    if gifting_product_form is None:
        product_edit_id = request.GET.get("gifting_product_edit")
        product_instance = GiftingProduct.objects.filter(pk=product_edit_id).first() if product_edit_id else None
        if product_instance:
            gifting_product_form = GiftingProductForm(instance=product_instance, prefix="gifting_product")
            gifting_product_form_mode = "gifting_product_update"
            gifting_product_form_record_id = product_instance.pk
        else:
            gifting_product_form = GiftingProductForm(prefix="gifting_product")

    return {
        "name": request.user.username,
        "current_tab_id": _get_request_tab_id(request),
        "customer_count": customers.count(),
        "vendor_count": vendors.count(),
        "story_count": stories.count(),
        "plan_count": plans.count(),
        "gifting_product_count": gifting_products.count(),
        "pending_customer_count": customers.filter(status="pending").count(),
        "pending_vendor_count": vendors.filter(status="pending").count(),
        "customers": customer_collection["items"],
        "vendors": vendor_collection["items"],
        "stories": story_collection["items"],
        "plans": plan_collection["items"],
        "gifting_products": product_collection["items"],
        "customers_page": customer_collection["page"],
        "vendors_page": vendor_collection["page"],
        "stories_page": story_collection["page"],
        "plans_page": plan_collection["page"],
        "gifting_products_page": product_collection["page"],
        "customers_search_query": customer_collection["search_query"],
        "vendors_search_query": vendor_collection["search_query"],
        "stories_search_query": story_collection["search_query"],
        "plans_search_query": plan_collection["search_query"],
        "gifting_products_search_query": product_collection["search_query"],
        "customers_result_count": customer_collection["result_count"],
        "vendors_result_count": vendor_collection["result_count"],
        "stories_result_count": story_collection["result_count"],
        "plans_result_count": plan_collection["result_count"],
        "gifting_products_result_count": product_collection["result_count"],
        "customers_reset_url": customer_collection["reset_url"],
        "vendors_reset_url": vendor_collection["reset_url"],
        "stories_reset_url": story_collection["reset_url"],
        "plans_reset_url": plan_collection["reset_url"],
        "gifting_products_reset_url": product_collection["reset_url"],
        "customers_pagination_links": customer_collection["pagination_links"],
        "vendors_pagination_links": vendor_collection["pagination_links"],
        "stories_pagination_links": story_collection["pagination_links"],
        "plans_pagination_links": plan_collection["pagination_links"],
        "gifting_products_pagination_links": product_collection["pagination_links"],
        "latest_stories": stories[:3],
        "customer_form": customer_form,
        "vendor_form": vendor_form,
        "story_form": story_form,
        "gifting_product_form": gifting_product_form,
        "customer_form_mode": customer_form_mode,
        "vendor_form_mode": vendor_form_mode,
        "story_form_mode": story_form_mode,
        "gifting_product_form_mode": gifting_product_form_mode,
        "customer_form_record_id": customer_form_record_id,
        "vendor_form_record_id": vendor_form_record_id,
        "story_form_record_id": story_form_record_id,
        "gifting_product_form_record_id": gifting_product_form_record_id,
        **_build_support_admin_panel_context(request),
        **_build_vendor_support_admin_panel_context(request),
    }


def admin_auth_hub(request):
    auth_context = _get_active_auth_context(request)
    if auth_context["role"] == "superuser":
        return superuser_dashboard(request)
    if auth_context["role"]:
        return _redirect_access_denied(request, auth_context)

    action = request.POST.get("action") or request.GET.get("action")
    if not action and request.method == "POST":
        if "identifier" in request.POST:
            action = "login"
        else:
            action = "admin_signup"

    if action == "admin_signup":
        return admin_signup(request)

    request.POST = request.POST.copy()
    request.POST["admin_only"] = "1"
    request.GET = request.GET.copy()
    request.GET["admin"] = "1"
    return login_view(request)

def admin_signup(request):
    from django.contrib.auth.models import User
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        email = (request.POST.get("email") or "").strip()
        password = request.POST.get("password") or ""

        try:
            validate_password(password)
        except ValidationError as exc:
            return render(
                request,
                "accounts/admin_signup.html",
                {
                    "error": " ".join(exc.messages),
                    "form_data": request.POST,
                },
            )

        if User.objects.filter(username=username).exists():
            return render(
                request,
                "accounts/admin_signup.html",
                {
                    "error": "A superadmin account with this username already exists.",
                    "form_data": request.POST,
                },
            )

        user = User.objects.create_superuser(
            username=username,
            email=email,
            password=password,
        )

        return render(
            request,
            "accounts/signup_success.html",
            {
                "account_type": "Superadmin",
                "license_number": "ADMIN-SUPER",
            },
        )

    return render(request, "accounts/admin_signup.html")


@_role_required("superuser")
def superuser_dashboard(request):
    auth_context = request.auth_context
    if request.method == "POST":
        action = request.POST.get("dashboard_action")
        record_id = request.POST.get("record_id")

        if action == "customer_create":
            customer_form = CustomerDashboardForm(
                request.POST,
                prefix="customer",
                require_password=True,
            )
            if customer_form.is_valid():
                customer = customer_form.save()
                messages.success(request, f"Customer {customer.name} was created successfully.")
                return _redirect_dashboard_with_anchor(request, "customersSection")

            return render(
                request,
                "accounts/superuser_dashboard.html",
                _build_dashboard_context(
                    request,
                    customer_form=customer_form,
                    customer_form_mode="customer_create",
                ),
            )

        if action == "customer_update":
            customer = get_object_or_404(Customer, pk=record_id)
            customer_form = CustomerDashboardForm(
                request.POST,
                instance=customer,
                prefix="customer",
            )
            if customer_form.is_valid():
                customer = customer_form.save()
                messages.success(request, f"Customer {customer.name} was updated successfully.")
                return _redirect_dashboard_with_anchor(request, "customersSection")

            return render(
                request,
                "accounts/superuser_dashboard.html",
                _build_dashboard_context(
                    request,
                    customer_form=customer_form,
                    customer_form_mode="customer_update",
                    customer_form_record_id=customer.pk,
                ),
            )

        if action == "customer_delete":
            customer = get_object_or_404(Customer, pk=record_id)
            customer_name = customer.name
            customer.delete()
            messages.success(request, f"Customer {customer_name} was deleted successfully.")
            return _redirect_dashboard_with_anchor(request, "customersSection")

        if action == "vendor_create":
            vendor_form = VendorDashboardForm(
                request.POST,
                prefix="vendor",
                require_password=True,
            )
            if vendor_form.is_valid():
                vendor = vendor_form.save()
                messages.success(request, f"Vendor {vendor.business_name} was created successfully.")
                return _redirect_dashboard_with_anchor(request, "vendorsSection")

            return render(
                request,
                "accounts/superuser_dashboard.html",
                _build_dashboard_context(
                    request,
                    vendor_form=vendor_form,
                    vendor_form_mode="vendor_create",
                ),
            )

        if action == "vendor_update":
            vendor = get_object_or_404(Vendor, pk=record_id)
            vendor_form = VendorDashboardForm(
                request.POST,
                instance=vendor,
                prefix="vendor",
            )
            if vendor_form.is_valid():
                vendor = vendor_form.save()
                messages.success(request, f"Vendor {vendor.business_name} was updated successfully.")
                return _redirect_dashboard_with_anchor(request, "vendorsSection")

            return render(
                request,
                "accounts/superuser_dashboard.html",
                _build_dashboard_context(
                    request,
                    vendor_form=vendor_form,
                    vendor_form_mode="vendor_update",
                    vendor_form_record_id=vendor.pk,
                ),
            )

        if action == "vendor_delete":
            vendor = get_object_or_404(Vendor, pk=record_id)
            vendor_name = vendor.business_name
            vendor.delete()
            messages.success(request, f"Vendor {vendor_name} was deleted successfully.")
            return _redirect_dashboard_with_anchor(request, "vendorsSection")

        if action == "story_create":
            story_form = CustomerStoryForm(
                request.POST,
                request.FILES,
                prefix="story",
            )
            if story_form.is_valid():
                story = story_form.save()
                messages.success(request, f"Story {story.title} was created successfully.")
                return _redirect_dashboard_with_anchor(request, "storiesSection")

            return render(
                request,
                "accounts/superuser_dashboard.html",
                _build_dashboard_context(
                    request,
                    story_form=story_form,
                    story_form_mode="story_create",
                ),
            )

        if action == "story_update":
            story = get_object_or_404(CustomerStory, pk=record_id)
            story_form = CustomerStoryForm(
                request.POST,
                request.FILES,
                instance=story,
                prefix="story",
            )
            if story_form.is_valid():
                story = story_form.save()
                messages.success(request, f"Story {story.title} was updated successfully.")
                return _redirect_dashboard_with_anchor(request, "storiesSection")

            return render(
                request,
                "accounts/superuser_dashboard.html",
                _build_dashboard_context(
                    request,
                    story_form=story_form,
                    story_form_mode="story_update",
                    story_form_record_id=story.pk,
                ),
            )

        if action == "story_delete":
            story = get_object_or_404(CustomerStory, pk=record_id)
            story_title = story.title
            story.delete()
            messages.success(request, f"Story {story_title} was deleted successfully.")
            return _redirect_dashboard_with_anchor(request, "storiesSection")

        if action == "gifting_product_create":
            gifting_product_form = GiftingProductForm(
                request.POST,
                request.FILES,
                prefix="gifting_product",
            )
            if gifting_product_form.is_valid():
                product = gifting_product_form.save()
                messages.success(request, f"Gifting product {product.name} was created successfully.")
                return _redirect_dashboard_with_anchor(request, "giftingProductsSection")

            return render(
                request,
                "accounts/superuser_dashboard.html",
                _build_dashboard_context(
                    request,
                    gifting_product_form=gifting_product_form,
                    gifting_product_form_mode="gifting_product_create",
                ),
            )

        if action == "gifting_product_update":
            product = get_object_or_404(GiftingProduct, pk=record_id)
            gifting_product_form = GiftingProductForm(
                request.POST,
                request.FILES,
                instance=product,
                prefix="gifting_product",
            )
            if gifting_product_form.is_valid():
                product = gifting_product_form.save()
                messages.success(request, f"Gifting product {product.name} was updated successfully.")
                return _redirect_dashboard_with_anchor(request, "giftingProductsSection")

            return render(
                request,
                "accounts/superuser_dashboard.html",
                _build_dashboard_context(
                    request,
                    gifting_product_form=gifting_product_form,
                    gifting_product_form_mode="gifting_product_update",
                    gifting_product_form_record_id=product.pk,
                ),
            )

        if action == "gifting_product_delete":
            product = get_object_or_404(GiftingProduct, pk=record_id)
            product_name = product.name
            product.delete()
            messages.success(request, f"Gifting product {product_name} was deleted successfully.")
            return _redirect_dashboard_with_anchor(request, "giftingProductsSection")

    return render(
        request,
        "accounts/superuser_dashboard.html",
        _build_dashboard_context(request),
    )
