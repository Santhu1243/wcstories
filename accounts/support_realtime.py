from __future__ import annotations

import asyncio
from collections import defaultdict

from asgiref.sync import async_to_sync

from .support_service import (
    build_customer_chat_payload,
    build_vendor_chat_payload,
    get_admin_conversation_summary,
    get_admin_unread_count,
    list_admin_conversations,
    serialize_message,
)


class SupportRealtimeBroker:
    def __init__(self):
        self._lock = asyncio.Lock()
        self._customer_channels = defaultdict(set)
        self._vendor_channels = defaultdict(set)
        self._admin_channels = set()

    async def register_customer(self, customer_id: int):
        queue = asyncio.Queue()
        async with self._lock:
            self._customer_channels[customer_id].add(queue)
        await self.broadcast_presence()
        return queue

    async def unregister_customer(self, customer_id: int, queue):
        async with self._lock:
            self._customer_channels[customer_id].discard(queue)
            if not self._customer_channels[customer_id]:
                self._customer_channels.pop(customer_id, None)
        await self.broadcast_presence()

    async def register_vendor(self, vendor_id: int):
        queue = asyncio.Queue()
        async with self._lock:
            self._vendor_channels[vendor_id].add(queue)
        await self.broadcast_presence()
        return queue

    async def unregister_vendor(self, vendor_id: int, queue):
        async with self._lock:
            self._vendor_channels[vendor_id].discard(queue)
            if not self._vendor_channels[vendor_id]:
                self._vendor_channels.pop(vendor_id, None)
        await self.broadcast_presence()

    async def register_admin(self):
        queue = asyncio.Queue()
        async with self._lock:
            self._admin_channels.add(queue)
        await self.broadcast_presence()
        return queue

    async def unregister_admin(self, queue):
        async with self._lock:
            self._admin_channels.discard(queue)
        await self.broadcast_presence()

    async def broadcast_presence(self):
        payload = {
            "type": "presence",
            "online": bool(self._admin_channels),
        }
        await self.broadcast_to_all_customers(payload)
        await self.broadcast_to_all_vendors(payload)
        await self.broadcast_to_admins(payload)

    async def broadcast_to_customer(self, customer_id: int, payload: dict):
        async with self._lock:
            queues = list(self._customer_channels.get(customer_id, set()))
        for queue in queues:
            await queue.put(payload)

    async def broadcast_to_vendor(self, vendor_id: int, payload: dict):
        async with self._lock:
            queues = list(self._vendor_channels.get(vendor_id, set()))
        for queue in queues:
            await queue.put(payload)

    async def broadcast_to_all_customers(self, payload: dict):
        async with self._lock:
            queues = [queue for group in self._customer_channels.values() for queue in group]
        for queue in queues:
            await queue.put(payload)

    async def broadcast_to_all_vendors(self, payload: dict):
        async with self._lock:
            queues = [queue for group in self._vendor_channels.values() for queue in group]
        for queue in queues:
            await queue.put(payload)

    async def broadcast_to_admins(self, payload: dict):
        async with self._lock:
            queues = list(self._admin_channels)
        for queue in queues:
            await queue.put(payload)

    async def get_presence_state(self):
        async with self._lock:
            return bool(self._admin_channels)


broker = SupportRealtimeBroker()


def get_support_presence_state():
    return async_to_sync(broker.get_presence_state)()


def publish_support_message_created(message):
    message_payload = serialize_message(message)
    admin_summary = get_admin_conversation_summary(message.conversation_id)

    if message.conversation.customer_id:
        customer_payload = build_customer_chat_payload(message.conversation.customer)
        async_to_sync(broker.broadcast_to_customer)(
            message.conversation.customer_id,
            {
                "type": "message.created",
                "message": message_payload,
                "conversation": customer_payload["conversation"],
                "conversation_kind": "customer",
                "unread_count": customer_payload["unread_count"],
            },
        )
    elif message.conversation.vendor_id:
        vendor_payload = build_vendor_chat_payload(message.conversation.vendor)
        async_to_sync(broker.broadcast_to_vendor)(
            message.conversation.vendor_id,
            {
                "type": "message.created",
                "message": message_payload,
                "conversation": vendor_payload["conversation"],
                "conversation_kind": "vendor",
                "unread_count": vendor_payload["unread_count"],
            },
        )

    async_to_sync(broker.broadcast_to_admins)(
        {
            "type": "message.created",
            "message": message_payload,
            "conversation": admin_summary,
            "conversation_kind": admin_summary["conversation_kind"] if admin_summary else "",
            "unread_count": get_admin_unread_count(),
        },
    )


def publish_support_messages_read(conversation, *, reader_role: str):
    customer_unread_count = 0
    vendor_unread_count = 0
    if conversation.customer_id:
        customer_unread_count = build_customer_chat_payload(conversation.customer)["unread_count"]
    elif conversation.vendor_id:
        vendor_unread_count = build_vendor_chat_payload(conversation.vendor)["unread_count"]
    admin_conversations = list_admin_conversations()
    admin_summary = next(
        (item for item in admin_conversations if item["id"] == conversation.pk),
        None,
    )
    if admin_summary is None:
        admin_summary = get_admin_conversation_summary(conversation.pk)

    payload = {
        "type": "messages.read",
        "conversation_id": conversation.pk,
        "reader_role": reader_role,
        "conversation_kind": admin_summary["conversation_kind"] if admin_summary else "",
        "customer_unread_count": customer_unread_count,
        "vendor_unread_count": vendor_unread_count,
        "admin_unread_count": get_admin_unread_count(),
        "conversation": admin_summary,
    }
    if conversation.customer_id:
        async_to_sync(broker.broadcast_to_customer)(conversation.customer_id, payload)
    elif conversation.vendor_id:
        async_to_sync(broker.broadcast_to_vendor)(conversation.vendor_id, payload)
    async_to_sync(broker.broadcast_to_admins)(payload)


def publish_admin_snapshot():
    async_to_sync(broker.broadcast_to_admins)(
        {
            "type": "admin.snapshot",
            "conversations": list_admin_conversations(),
            "unread_count": get_admin_unread_count(),
        },
    )
