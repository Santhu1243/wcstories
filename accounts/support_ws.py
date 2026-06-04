from __future__ import annotations

import asyncio
import json
from http.cookies import SimpleCookie
from urllib.parse import parse_qs

from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib.auth import SESSION_KEY, get_user_model
from django.contrib.sessions.backends.db import SessionStore

from .models import Customer, Vendor
from .support_realtime import broker


def _parse_query_string(scope):
    raw_query = (scope.get("query_string") or b"").decode("utf-8", "ignore")
    parsed = parse_qs(raw_query)
    return {key: values[0] for key, values in parsed.items() if values}


def _load_session_payload(scope):
    headers = dict(scope.get("headers") or [])
    cookie_header = headers.get(b"cookie", b"").decode("utf-8", "ignore")
    cookies = SimpleCookie()
    cookies.load(cookie_header)
    session_cookie = cookies.get(settings.SESSION_COOKIE_NAME)
    if not session_cookie:
        return {}, ""

    session = SessionStore(session_cookie.value)
    session_data = session.load() or {}
    query = _parse_query_string(scope)
    tab_id = (query.get("tab_id") or "").strip()[:128]
    return session_data, tab_id


def _get_auth_payload(session_data, tab_id):
    contexts = session_data.get("tab_auth_contexts")
    contexts = contexts if isinstance(contexts, dict) else {}
    if tab_id:
        payload = contexts.get(tab_id)
        return payload if isinstance(payload, dict) else None

    legacy_role = session_data.get("account_role")
    if legacy_role in {"customer", "vendor", "superuser"}:
        return {
            "role": legacy_role,
            "display_name": session_data.get("display_name", ""),
            "account_id": session_data.get("account_id"),
            "account_email": session_data.get("account_email"),
            "customer_plan_locked": session_data.get("customer_plan_locked", False),
        }
    return None


def _authenticate_customer(scope):
    session_data, tab_id = _load_session_payload(scope)
    payload = _get_auth_payload(session_data, tab_id)
    if not payload or payload.get("role") != "customer":
        return None

    customer_id = payload.get("account_id")
    if customer_id:
        customer = Customer.objects.filter(pk=customer_id, status="active").first()
        if customer:
            return customer

    account_email = payload.get("account_email")
    if account_email:
        return Customer.objects.filter(email=account_email, status="active").first()

    return None


def _authenticate_vendor(scope):
    session_data, tab_id = _load_session_payload(scope)
    payload = _get_auth_payload(session_data, tab_id)
    if not payload or payload.get("role") != "vendor":
        return None

    vendor_id = payload.get("account_id")
    if vendor_id:
        vendor = Vendor.objects.filter(pk=vendor_id, status="active").first()
        if vendor:
            return vendor

    account_email = payload.get("account_email")
    if account_email:
        return Vendor.objects.filter(email=account_email, status="active").first()

    return None


def _authenticate_superuser(scope):
    user_model = get_user_model()
    session_data, tab_id = _load_session_payload(scope)
    payload = _get_auth_payload(session_data, tab_id)
    if payload and payload.get("role") == "superuser":
        account_id = payload.get("account_id")
        if account_id:
            return user_model.objects.filter(pk=account_id, is_superuser=True).first()

        account_email = payload.get("account_email")
        if account_email:
            return user_model.objects.filter(email=account_email, is_superuser=True).first()
        return None

    if tab_id:
        return None

    user_id = session_data.get(SESSION_KEY)
    if not user_id:
        return None

    return user_model.objects.filter(pk=user_id, is_superuser=True).first()


async def _send_json(send, payload):
    await send(
        {
            "type": "websocket.send",
            "text": json.dumps(payload),
        }
    )


async def _close(send, code):
    await send({"type": "websocket.close", "code": code})


async def _forward_queue(send, queue):
    try:
        while True:
            payload = await queue.get()
            await _send_json(send, payload)
    except asyncio.CancelledError:
        return


async def _handle_socket(scope, receive, send, *, role, actor_id):
    await send({"type": "websocket.accept"})
    if role == "customer":
        queue = await broker.register_customer(actor_id)
    elif role == "vendor":
        queue = await broker.register_vendor(actor_id)
    else:
        queue = await broker.register_admin()

    forward_task = asyncio.create_task(_forward_queue(send, queue))
    await _send_json(
        send,
        {
            "type": "connection.ready",
            "role": role,
        },
    )

    try:
        while True:
            event = await receive()
            if event["type"] == "websocket.disconnect":
                break

            if event["type"] == "websocket.receive":
                raw_text = event.get("text")
                if raw_text == "ping":
                    await _send_json(send, {"type": "pong"})
    finally:
        forward_task.cancel()
        try:
            await forward_task
        except asyncio.CancelledError:
            pass

        if role == "customer":
            await broker.unregister_customer(actor_id, queue)
        elif role == "vendor":
            await broker.unregister_vendor(actor_id, queue)
        else:
            await broker.unregister_admin(queue)


async def application(scope, receive, send):
    path = scope.get("path", "")
    if path == "/ws/support/customer/":
        customer = await sync_to_async(_authenticate_customer)(scope)
        if not customer:
            await _close(send, 4401)
            return
        await _handle_socket(scope, receive, send, role="customer", actor_id=customer.pk)
        return

    if path == "/ws/support/admin/":
        admin_user = await sync_to_async(_authenticate_superuser)(scope)
        if not admin_user:
            await _close(send, 4401)
            return
        await _handle_socket(scope, receive, send, role="superadmin", actor_id=admin_user.pk)
        return

    if path == "/ws/support/vendor/":
        vendor = await sync_to_async(_authenticate_vendor)(scope)
        if not vendor:
            await _close(send, 4401)
            return
        await _handle_socket(scope, receive, send, role="vendor", actor_id=vendor.pk)
        return

    await _close(send, 4404)
