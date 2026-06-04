from __future__ import annotations

from pathlib import Path
from typing import Iterable

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, OuterRef, Q, Subquery
from django.urls import reverse
from django.utils import timezone
from django.utils.text import Truncator

from .models import (
    Customer,
    SupportAdminNotification,
    SupportConversation,
    SupportConversationParticipant,
    SupportMessage,
    SupportMessageAttachment,
    Vendor,
)


SUPPORT_CUSTOMER_ROLE = "customer"
SUPPORT_VENDOR_ROLE = "vendor"
SUPPORT_SUPERADMIN_ROLE = "superadmin"
SUPPORT_MESSAGE_MAX_LENGTH = 2000
SUPPORT_ATTACHMENT_MAX_FILES = getattr(settings, "SUPPORT_ATTACHMENT_MAX_FILES", 5)


class SupportChatError(ValueError):
    pass


def _support_attachment_original_name(file) -> str:
    return Path(file.name or "attachment").name[:255]


def get_primary_superadmin():
    user_model = get_user_model()
    return user_model.objects.filter(is_superuser=True).order_by("pk").first()


def get_support_presence_default():
    return get_primary_superadmin() is not None


@transaction.atomic
def get_or_create_customer_conversation(customer: Customer, assigned_admin=None) -> SupportConversation:
    conversation, created = SupportConversation.objects.select_for_update().get_or_create(
        customer=customer,
        defaults={
            "assigned_admin": assigned_admin or get_primary_superadmin(),
            "last_message_at": timezone.now(),
        },
    )
    ensure_support_participant(
        conversation,
        role=SUPPORT_CUSTOMER_ROLE,
        customer=customer,
    )

    if not conversation.assigned_admin and assigned_admin:
        conversation.assigned_admin = assigned_admin
        conversation.save(update_fields=["assigned_admin", "updated_at"])

    if conversation.assigned_admin:
        ensure_support_participant(
            conversation,
            role=SUPPORT_SUPERADMIN_ROLE,
            admin_user=conversation.assigned_admin,
        )

    if created and conversation.last_message_at is None:
        conversation.last_message_at = timezone.now()
        conversation.save(update_fields=["last_message_at", "updated_at"])

    return conversation


@transaction.atomic
def get_or_create_vendor_conversation(vendor: Vendor, assigned_admin=None) -> SupportConversation:
    conversation, created = SupportConversation.objects.select_for_update().get_or_create(
        vendor=vendor,
        defaults={
            "assigned_admin": assigned_admin or get_primary_superadmin(),
            "subject": "Vendor Support",
            "last_message_at": timezone.now(),
        },
    )
    ensure_support_participant(
        conversation,
        role=SUPPORT_VENDOR_ROLE,
        vendor=vendor,
    )

    if not conversation.assigned_admin and assigned_admin:
        conversation.assigned_admin = assigned_admin
        conversation.save(update_fields=["assigned_admin", "updated_at"])

    if conversation.assigned_admin:
        ensure_support_participant(
            conversation,
            role=SUPPORT_SUPERADMIN_ROLE,
            admin_user=conversation.assigned_admin,
        )

    if created and conversation.last_message_at is None:
        conversation.last_message_at = timezone.now()
        conversation.save(update_fields=["last_message_at", "updated_at"])

    return conversation


def ensure_support_participant(
    conversation: SupportConversation,
    *,
    role: str,
    customer: Customer | None = None,
    vendor: Vendor | None = None,
    admin_user=None,
):
    if role == SUPPORT_CUSTOMER_ROLE and customer:
        participant, _ = SupportConversationParticipant.objects.get_or_create(
            conversation=conversation,
            customer=customer,
            defaults={"role": SUPPORT_CUSTOMER_ROLE},
        )
        return participant

    if role == SUPPORT_VENDOR_ROLE and vendor:
        participant, _ = SupportConversationParticipant.objects.get_or_create(
            conversation=conversation,
            vendor=vendor,
            defaults={"role": SUPPORT_VENDOR_ROLE},
        )
        return participant

    if role == SUPPORT_SUPERADMIN_ROLE and admin_user:
        participant, _ = SupportConversationParticipant.objects.get_or_create(
            conversation=conversation,
            admin_user=admin_user,
            defaults={"role": SUPPORT_SUPERADMIN_ROLE},
        )
        return participant

    return None


def get_support_attachment_config():
    return {
        "max_bytes": int(getattr(settings, "SUPPORT_ATTACHMENT_MAX_BYTES", 10 * 1024 * 1024)),
        "max_files": int(getattr(settings, "SUPPORT_ATTACHMENT_MAX_FILES", SUPPORT_ATTACHMENT_MAX_FILES)),
        "allowed_extensions": [
            item.lower()
            for item in getattr(settings, "SUPPORT_ATTACHMENT_ALLOWED_EXTENSIONS", [])
        ],
        "allowed_content_types": [
            item.lower()
            for item in getattr(settings, "SUPPORT_ATTACHMENT_ALLOWED_CONTENT_TYPES", [])
        ],
    }


def validate_support_message_body(raw_body: str, *, has_attachments: bool = False) -> str:
    normalized_body = (raw_body or "").strip()
    if not normalized_body and not has_attachments:
        raise SupportChatError("Enter a message before sending.")
    if len(normalized_body) > SUPPORT_MESSAGE_MAX_LENGTH:
        raise SupportChatError(
            f"Messages can be up to {SUPPORT_MESSAGE_MAX_LENGTH} characters long."
        )
    return normalized_body


def validate_support_attachments(attachments) -> list:
    files = [file for file in attachments or [] if file]
    config = get_support_attachment_config()
    max_files = config["max_files"]
    max_bytes = config["max_bytes"]
    allowed_extensions = set(config["allowed_extensions"])
    allowed_content_types = set(config["allowed_content_types"])

    if len(files) > max_files:
        raise SupportChatError(f"You can attach up to {max_files} files at once.")

    for file in files:
        original_name = _support_attachment_original_name(file)
        extension = Path(original_name).suffix.lower()
        content_type = (getattr(file, "content_type", "") or "").lower()
        size = int(getattr(file, "size", 0) or 0)

        if not original_name:
            raise SupportChatError("One attachment is missing a file name.")
        if size <= 0:
            raise SupportChatError(f"{original_name} is empty.")
        if size > max_bytes:
            limit_mb = max_bytes / (1024 * 1024)
            raise SupportChatError(f"{original_name} must be {limit_mb:g} MB or smaller.")
        if allowed_extensions and extension not in allowed_extensions:
            raise SupportChatError(f"{original_name} is not an allowed file type.")
        if (
            allowed_content_types
            and content_type
            and content_type != "application/octet-stream"
            and content_type not in allowed_content_types
        ):
            raise SupportChatError(f"{original_name} is not an allowed file type.")

    return files


@transaction.atomic
def post_support_message(
    conversation: SupportConversation,
    *,
    sender_role: str,
    body: str,
    sender_customer: Customer | None = None,
    sender_vendor: Vendor | None = None,
    sender_admin=None,
    attachments=None,
):
    attachment_files = validate_support_attachments(attachments)
    normalized_body = validate_support_message_body(body, has_attachments=bool(attachment_files))

    if sender_role == SUPPORT_CUSTOMER_ROLE:
        if sender_customer is None or sender_customer.pk != conversation.customer_id:
            raise SupportChatError("You do not have permission to send this message.")

        recipient_admin = conversation.assigned_admin or get_primary_superadmin()
        if recipient_admin and conversation.assigned_admin_id != recipient_admin.pk:
            conversation.assigned_admin = recipient_admin
            conversation.save(update_fields=["assigned_admin", "updated_at"])

        ensure_support_participant(
            conversation,
            role=SUPPORT_CUSTOMER_ROLE,
            customer=sender_customer,
        )
        if recipient_admin:
            ensure_support_participant(
                conversation,
                role=SUPPORT_SUPERADMIN_ROLE,
                admin_user=recipient_admin,
            )

        message = SupportMessage.objects.create(
            conversation=conversation,
            sender_role=SUPPORT_CUSTOMER_ROLE,
            sender_customer=sender_customer,
            recipient_role=SUPPORT_SUPERADMIN_ROLE,
            recipient_admin=recipient_admin,
            body=normalized_body,
        )
    elif sender_role == SUPPORT_VENDOR_ROLE:
        if sender_vendor is None or sender_vendor.pk != conversation.vendor_id:
            raise SupportChatError("You do not have permission to send this message.")

        recipient_admin = conversation.assigned_admin or get_primary_superadmin()
        if recipient_admin and conversation.assigned_admin_id != recipient_admin.pk:
            conversation.assigned_admin = recipient_admin
            conversation.save(update_fields=["assigned_admin", "updated_at"])

        ensure_support_participant(
            conversation,
            role=SUPPORT_VENDOR_ROLE,
            vendor=sender_vendor,
        )
        if recipient_admin:
            ensure_support_participant(
                conversation,
                role=SUPPORT_SUPERADMIN_ROLE,
                admin_user=recipient_admin,
            )

        message = SupportMessage.objects.create(
            conversation=conversation,
            sender_role=SUPPORT_VENDOR_ROLE,
            sender_vendor=sender_vendor,
            recipient_role=SUPPORT_SUPERADMIN_ROLE,
            recipient_admin=recipient_admin,
            body=normalized_body,
        )
    elif sender_role == SUPPORT_SUPERADMIN_ROLE:
        if sender_admin is None or not sender_admin.is_superuser:
            raise SupportChatError("Superadmin access is required to reply.")

        if conversation.assigned_admin_id != sender_admin.pk:
            conversation.assigned_admin = sender_admin
            conversation.save(update_fields=["assigned_admin", "updated_at"])

        ensure_support_participant(
            conversation,
            role=SUPPORT_SUPERADMIN_ROLE,
            admin_user=sender_admin,
        )
        if conversation.customer_id:
            ensure_support_participant(
                conversation,
                role=SUPPORT_CUSTOMER_ROLE,
                customer=conversation.customer,
            )
            recipient_role = SUPPORT_CUSTOMER_ROLE
            recipient_kwargs = {"recipient_customer": conversation.customer}
        elif conversation.vendor_id:
            ensure_support_participant(
                conversation,
                role=SUPPORT_VENDOR_ROLE,
                vendor=conversation.vendor,
            )
            recipient_role = SUPPORT_VENDOR_ROLE
            recipient_kwargs = {"recipient_vendor": conversation.vendor}
        else:
            raise SupportChatError("This conversation does not have a recipient.")

        message = SupportMessage.objects.create(
            conversation=conversation,
            sender_role=SUPPORT_SUPERADMIN_ROLE,
            sender_admin=sender_admin,
            recipient_role=recipient_role,
            body=normalized_body,
            **recipient_kwargs,
        )
    else:
        raise SupportChatError("Unsupported sender role.")

    for attachment_file in attachment_files:
        SupportMessageAttachment.objects.create(
            message=message,
            file=attachment_file,
            original_name=_support_attachment_original_name(attachment_file),
            content_type=getattr(attachment_file, "content_type", "") or "",
            size=int(getattr(attachment_file, "size", 0) or 0),
        )

    if sender_role == SUPPORT_CUSTOMER_ROLE:
        create_admin_notifications_for_message(message)

    conversation.last_message_at = message.created_at
    conversation.save(update_fields=["last_message_at", "updated_at"])
    touch_participant_presence(
        conversation,
        role=sender_role,
        customer=sender_customer,
        vendor=sender_vendor,
        admin_user=sender_admin,
    )
    return message


def touch_participant_presence(
    conversation: SupportConversation,
    *,
    role: str,
    customer: Customer | None = None,
    vendor: Vendor | None = None,
    admin_user=None,
):
    now = timezone.now()
    if role == SUPPORT_CUSTOMER_ROLE and customer:
        participant = ensure_support_participant(
            conversation,
            role=role,
            customer=customer,
        )
    elif role == SUPPORT_VENDOR_ROLE and vendor:
        participant = ensure_support_participant(
            conversation,
            role=role,
            vendor=vendor,
        )
    elif role == SUPPORT_SUPERADMIN_ROLE and admin_user:
        participant = ensure_support_participant(
            conversation,
            role=role,
            admin_user=admin_user,
        )
    else:
        participant = None

    if participant:
        participant.last_seen_at = now
        participant.save(update_fields=["last_seen_at"])


def mark_conversation_read(
    conversation: SupportConversation,
    *,
    viewer_role: str,
    customer: Customer | None = None,
    vendor: Vendor | None = None,
    admin_user=None,
):
    now = timezone.now()
    if viewer_role == SUPPORT_CUSTOMER_ROLE:
        unread_messages = conversation.messages.filter(
            recipient_role=SUPPORT_CUSTOMER_ROLE,
            is_read=False,
        )
        touch_participant_presence(
            conversation,
            role=SUPPORT_CUSTOMER_ROLE,
            customer=customer,
        )
    elif viewer_role == SUPPORT_VENDOR_ROLE:
        unread_messages = conversation.messages.filter(
            recipient_role=SUPPORT_VENDOR_ROLE,
            is_read=False,
        )
        touch_participant_presence(
            conversation,
            role=SUPPORT_VENDOR_ROLE,
            vendor=vendor,
        )
    elif viewer_role == SUPPORT_SUPERADMIN_ROLE:
        unread_messages = conversation.messages.filter(
            recipient_role=SUPPORT_SUPERADMIN_ROLE,
            is_read=False,
        )
        touch_participant_presence(
            conversation,
            role=SUPPORT_SUPERADMIN_ROLE,
            admin_user=admin_user,
        )
    else:
        raise SupportChatError("Unsupported viewer role.")

    updated_count = unread_messages.update(is_read=True, read_at=now)
    return updated_count


def get_customer_unread_count(customer: Customer) -> int:
    conversation = SupportConversation.objects.filter(customer=customer).first()
    if not conversation:
        return 0

    return conversation.messages.filter(
        recipient_role=SUPPORT_CUSTOMER_ROLE,
        is_read=False,
    ).count()


def get_vendor_unread_count(vendor: Vendor) -> int:
    conversation = SupportConversation.objects.filter(vendor=vendor).first()
    if not conversation:
        return 0

    return conversation.messages.filter(
        recipient_role=SUPPORT_VENDOR_ROLE,
        is_read=False,
    ).count()


def get_admin_unread_count(actor_role: str | None = None) -> int:
    queryset = SupportMessage.objects.filter(
        recipient_role=SUPPORT_SUPERADMIN_ROLE,
        is_read=False,
    )
    if actor_role == SUPPORT_CUSTOMER_ROLE:
        queryset = queryset.filter(conversation__customer__isnull=False)
    elif actor_role == SUPPORT_VENDOR_ROLE:
        queryset = queryset.filter(conversation__vendor__isnull=False)
    return queryset.count()


def _conversation_actor_role(conversation: SupportConversation) -> str:
    if conversation.vendor_id:
        return SUPPORT_VENDOR_ROLE
    return SUPPORT_CUSTOMER_ROLE


def _conversation_actor(conversation: SupportConversation):
    return conversation.vendor if conversation.vendor_id else conversation.customer


def _serialize_conversation_participant(conversation: SupportConversation):
    if conversation.vendor_id:
        vendor = conversation.vendor
        return {
            "id": vendor.pk,
            "name": vendor.business_name,
            "business_name": vendor.business_name,
            "owner_name": vendor.owner_name,
            "email": vendor.email,
            "phone": vendor.phone,
            "license_number": vendor.license_number,
            "joined_at": vendor.created_at.isoformat(),
        }

    customer = conversation.customer
    return {
        "id": customer.pk,
        "name": customer.name,
        "email": customer.email,
        "phone": customer.phone,
        "license_number": customer.license_number,
        "joined_at": customer.created_at.isoformat(),
    }


def _build_notification_body(message: SupportMessage):
    if message.body:
        return Truncator(message.body).chars(180)

    attachment_count = message.attachments.count()
    if attachment_count == 1:
        attachment = message.attachments.first()
        return f"Sent an attachment: {attachment.original_name if attachment else 'file'}"
    if attachment_count > 1:
        return f"Sent {attachment_count} attachments"
    return "Sent a new support message"


def create_admin_notifications_for_message(message: SupportMessage):
    if message.sender_role != SUPPORT_CUSTOMER_ROLE:
        return []

    user_model = get_user_model()
    admin_ids = list(
        user_model.objects.filter(is_superuser=True, is_active=True)
        .values_list("pk", flat=True)
    )
    if not admin_ids:
        return []

    customer_name = message.sender_customer.name if message.sender_customer else message.conversation.customer.name
    title = f"New message from {customer_name}"[:160]
    body = _build_notification_body(message)
    notifications = [
        SupportAdminNotification(
            recipient_admin_id=admin_id,
            conversation=message.conversation,
            message=message,
            title=title,
            body=body,
        )
        for admin_id in admin_ids
    ]
    return SupportAdminNotification.objects.bulk_create(
        notifications,
        ignore_conflicts=True,
    )


def get_admin_notification_unread_count(admin_user) -> int:
    if not admin_user or not admin_user.is_superuser:
        return 0
    return SupportAdminNotification.objects.filter(
        recipient_admin=admin_user,
        is_read=False,
    ).count()


def _notification_queryset(admin_user):
    return (
        SupportAdminNotification.objects.select_related(
            "conversation__customer",
            "conversation__vendor",
            "message",
        )
        .filter(recipient_admin=admin_user)
        .order_by("-created_at", "-pk")
    )


def serialize_admin_notification(notification: SupportAdminNotification):
    participant = _serialize_conversation_participant(notification.conversation)
    return {
        "id": notification.pk,
        "conversation_id": notification.conversation_id,
        "message_id": notification.message_id,
        "title": notification.title,
        "body": notification.body,
        "is_read": notification.is_read,
        "created_at": notification.created_at.isoformat(),
        "read_at": notification.read_at.isoformat() if notification.read_at else None,
        "conversation_kind": _conversation_actor_role(notification.conversation),
        "participant": participant,
        "customer": participant if notification.conversation.customer_id else None,
        "vendor": participant if notification.conversation.vendor_id else None,
    }


def list_admin_notifications(admin_user, *, limit: int = 30):
    if not admin_user or not admin_user.is_superuser:
        return []
    return [
        serialize_admin_notification(notification)
        for notification in _notification_queryset(admin_user)[:limit]
    ]


def build_admin_notification_payload(admin_user, *, limit: int = 30):
    return {
        "notifications": list_admin_notifications(admin_user, limit=limit),
        "unread_count": get_admin_notification_unread_count(admin_user),
    }


def mark_admin_notification_read(admin_user, notification_id: int, *, is_read: bool = True):
    if not admin_user or not admin_user.is_superuser:
        raise SupportChatError("Superadmin access is required.")

    notification = _notification_queryset(admin_user).filter(pk=notification_id).first()
    if notification is None:
        return None

    notification.is_read = is_read
    notification.read_at = timezone.now() if is_read else None
    notification.save(update_fields=["is_read", "read_at"])
    return notification


def mark_admin_conversation_notifications_read(admin_user, conversation: SupportConversation):
    if not admin_user or not admin_user.is_superuser:
        return 0
    return SupportAdminNotification.objects.filter(
        recipient_admin=admin_user,
        conversation=conversation,
        is_read=False,
    ).update(is_read=True, read_at=timezone.now())


def mark_all_admin_notifications_read(admin_user):
    if not admin_user or not admin_user.is_superuser:
        raise SupportChatError("Superadmin access is required.")
    return SupportAdminNotification.objects.filter(
        recipient_admin=admin_user,
        is_read=False,
    ).update(is_read=True, read_at=timezone.now())


def _admin_conversation_queryset(search_query: str = "", actor_role: str = SUPPORT_CUSTOMER_ROLE):
    latest_messages = SupportMessage.objects.filter(
        conversation=OuterRef("pk"),
    ).order_by("-created_at", "-pk")

    queryset = (
        SupportConversation.objects.select_related("customer", "vendor", "assigned_admin")
        .annotate(
            unread_count=Count(
                "messages",
                filter=Q(
                    messages__recipient_role=SUPPORT_SUPERADMIN_ROLE,
                    messages__is_read=False,
                ),
            ),
            latest_message_body=Subquery(latest_messages.values("body")[:1]),
            latest_sender_role=Subquery(latest_messages.values("sender_role")[:1]),
            latest_message_created_at=Subquery(latest_messages.values("created_at")[:1]),
        )
        .order_by("-last_message_at", "-updated_at")
    )

    if actor_role == SUPPORT_VENDOR_ROLE:
        queryset = queryset.filter(vendor__isnull=False)
    elif actor_role == SUPPORT_CUSTOMER_ROLE:
        queryset = queryset.filter(customer__isnull=False)

    normalized_query = (search_query or "").strip()
    if normalized_query:
        if actor_role == SUPPORT_VENDOR_ROLE:
            queryset = queryset.filter(
                Q(vendor__business_name__icontains=normalized_query)
                | Q(vendor__owner_name__icontains=normalized_query)
                | Q(vendor__phone__icontains=normalized_query)
                | Q(vendor__email__icontains=normalized_query)
                | Q(vendor__license_number__icontains=normalized_query)
                | Q(vendor__subscription_id__icontains=normalized_query)
            )
        else:
            queryset = queryset.filter(
                Q(customer__name__icontains=normalized_query)
                | Q(customer__phone__icontains=normalized_query)
                | Q(customer__email__icontains=normalized_query)
                | Q(customer__license_number__icontains=normalized_query)
            )

    return queryset


def list_admin_conversations(search_query: str = "", actor_role: str = SUPPORT_CUSTOMER_ROLE):
    return [
        serialize_admin_conversation_summary(item)
        for item in _admin_conversation_queryset(search_query, actor_role)
    ]


def get_admin_conversation_summary(conversation_id: int, actor_role: str | None = None):
    conversation = _admin_conversation_queryset(actor_role=actor_role or "").filter(pk=conversation_id).first()
    if conversation is None:
        return None
    return serialize_admin_conversation_summary(conversation)


def get_admin_conversation(conversation_id: int, actor_role: str | None = None) -> SupportConversation | None:
    queryset = SupportConversation.objects.select_related("customer", "vendor", "assigned_admin").filter(
        pk=conversation_id,
    )
    if actor_role == SUPPORT_CUSTOMER_ROLE:
        queryset = queryset.filter(customer__isnull=False)
    elif actor_role == SUPPORT_VENDOR_ROLE:
        queryset = queryset.filter(vendor__isnull=False)
    return queryset.first()


def get_conversation_messages(conversation: SupportConversation) -> list[SupportMessage]:
    return list(
        conversation.messages.select_related(
            "sender_customer",
            "sender_vendor",
            "sender_admin",
            "recipient_customer",
            "recipient_vendor",
            "recipient_admin",
        ).prefetch_related("attachments")
    )


def serialize_attachment(attachment: SupportMessageAttachment):
    content_type = attachment.content_type or ""
    return {
        "id": attachment.pk,
        "message_id": attachment.message_id,
        "name": attachment.original_name,
        "content_type": content_type,
        "size": attachment.size,
        "is_image": content_type.startswith("image/"),
        "download_url": reverse("support_message_attachment_download", args=[attachment.pk]),
    }


def serialize_message(message: SupportMessage):
    sender_name = ""
    if message.sender_role == SUPPORT_CUSTOMER_ROLE and message.sender_customer:
        sender_name = message.sender_customer.name
    elif message.sender_role == SUPPORT_VENDOR_ROLE and message.sender_vendor:
        sender_name = message.sender_vendor.business_name
    elif message.sender_admin:
        sender_name = message.sender_admin.get_full_name() or message.sender_admin.username
    else:
        sender_name = "Wedding Cloud Support"

    return {
        "id": message.pk,
        "conversation_id": message.conversation_id,
        "sender_role": message.sender_role,
        "sender_name": sender_name,
        "body": message.body,
        "attachments": [serialize_attachment(attachment) for attachment in message.attachments.all()],
        "created_at": message.created_at.isoformat(),
        "is_read": message.is_read,
        "read_at": message.read_at.isoformat() if message.read_at else None,
    }


def serialize_customer_conversation(conversation: SupportConversation):
    support_admin = conversation.assigned_admin or get_primary_superadmin()
    support_name = "Wedding Cloud Support"
    support_email = "support@weddingcloud.local"

    if support_admin:
        support_name = support_admin.get_full_name() or support_admin.username
        support_email = support_admin.email or support_email

    return {
        "id": conversation.pk,
        "subject": conversation.subject,
        "support_name": support_name,
        "support_email": support_email,
        "last_message_at": conversation.last_message_at.isoformat() if conversation.last_message_at else None,
        "is_open": conversation.is_open,
    }


def serialize_vendor_conversation(conversation: SupportConversation):
    support_admin = conversation.assigned_admin or get_primary_superadmin()
    support_name = "Wedding Cloud Vendor Support"
    support_email = "support@weddingcloud.local"

    if support_admin:
        support_name = support_admin.get_full_name() or support_admin.username
        support_email = support_admin.email or support_email

    return {
        "id": conversation.pk,
        "subject": conversation.subject,
        "support_name": support_name,
        "support_email": support_email,
        "last_message_at": conversation.last_message_at.isoformat() if conversation.last_message_at else None,
        "is_open": conversation.is_open,
    }


def serialize_admin_conversation_summary(conversation: SupportConversation):
    participant = _serialize_conversation_participant(conversation)
    conversation_kind = _conversation_actor_role(conversation)
    latest_body = getattr(conversation, "latest_message_body", "") or ""
    if not latest_body:
        latest_body = (
            conversation.messages.order_by("-created_at", "-pk")
            .values_list("body", flat=True)
            .first()
            or ""
        )
    latest_sender_role = getattr(conversation, "latest_sender_role", "") or ""
    if not latest_sender_role:
        latest_sender_role = (
            conversation.messages.order_by("-created_at", "-pk")
            .values_list("sender_role", flat=True)
            .first()
            or ""
        )
    return {
        "id": conversation.pk,
        "conversation_kind": conversation_kind,
        "participant": participant,
        "customer": participant if conversation_kind == SUPPORT_CUSTOMER_ROLE else None,
        "vendor": participant if conversation_kind == SUPPORT_VENDOR_ROLE else None,
        "unread_count": getattr(conversation, "unread_count", 0) or 0,
        "latest_message_preview": _build_latest_message_preview(conversation, latest_body),
        "latest_sender_role": latest_sender_role,
        "latest_message_at": (
            conversation.last_message_at.isoformat() if conversation.last_message_at else None
        ),
        "assigned_admin_name": (
            conversation.assigned_admin.get_full_name() or conversation.assigned_admin.username
            if conversation.assigned_admin
            else ""
        ),
    }


def _build_latest_message_preview(conversation: SupportConversation, latest_body: str):
    if latest_body:
        return Truncator(latest_body).chars(96)

    latest_message = (
        conversation.messages.order_by("-created_at", "-pk")
        .prefetch_related("attachments")
        .first()
    )
    if not latest_message:
        return ""

    attachments = list(latest_message.attachments.all())
    if not attachments:
        return ""
    if len(attachments) == 1:
        return f"Attachment: {Truncator(attachments[0].original_name).chars(72)}"
    return f"{len(attachments)} attachments"


def serialize_admin_conversation_detail(conversation: SupportConversation):
    summary = serialize_admin_conversation_summary(conversation)
    summary["messages"] = [serialize_message(message) for message in get_conversation_messages(conversation)]
    summary["participant"]["conversation_subject"] = conversation.subject
    if summary.get("customer"):
        summary["customer"]["conversation_subject"] = conversation.subject
    if summary.get("vendor"):
        summary["vendor"]["conversation_subject"] = conversation.subject
    return summary


def build_customer_chat_payload(customer: Customer):
    conversation = get_or_create_customer_conversation(customer)
    messages = get_conversation_messages(conversation)
    return {
        "conversation": serialize_customer_conversation(conversation),
        "messages": [serialize_message(message) for message in messages],
        "unread_count": conversation.messages.filter(
            recipient_role=SUPPORT_CUSTOMER_ROLE,
            is_read=False,
        ).count(),
    }


def build_vendor_chat_payload(vendor: Vendor):
    conversation = get_or_create_vendor_conversation(vendor)
    messages = get_conversation_messages(conversation)
    return {
        "conversation": serialize_vendor_conversation(conversation),
        "messages": [serialize_message(message) for message in messages],
        "unread_count": conversation.messages.filter(
            recipient_role=SUPPORT_VENDOR_ROLE,
            is_read=False,
        ).count(),
    }


def build_admin_chat_payload(
    active_conversation_id: int | None = None,
    search_query: str = "",
    actor_role: str = SUPPORT_CUSTOMER_ROLE,
):
    conversation_list = list(_admin_conversation_queryset(search_query, actor_role))
    active_conversation = None
    if active_conversation_id:
        active_conversation = next(
            (conversation for conversation in conversation_list if conversation.pk == active_conversation_id),
            None,
        )
    if active_conversation is None and conversation_list:
        active_conversation = conversation_list[0]

    return {
        "conversations": [serialize_admin_conversation_summary(conversation) for conversation in conversation_list],
        "active_conversation": (
            serialize_admin_conversation_detail(active_conversation)
            if active_conversation is not None
            else None
        ),
        "unread_count": sum(
            conversation.unread_count or 0
            for conversation in conversation_list
        ),
    }


def serialize_messages(messages: Iterable[SupportMessage]):
    return [serialize_message(message) for message in messages]
