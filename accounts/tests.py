from django.contrib.auth.models import User
from django.contrib.auth.hashers import check_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from datetime import date, timedelta
from unittest.mock import patch
from urllib.parse import urlencode

import hashlib

from .google_holidays import parse_google_ics_events
from .models import (
    Customer,
    CustomerBooking,
    CustomerStory,
    GiftingProduct,
    SupportAdminNotification,
    SupportConversation,
    SupportConversationParticipant,
    SupportMessage,
    SupportMessageAttachment,
    Vendor,
    VendorAvailability,
    VendorCalendarEvent,
    VendorPhoto,
    WeddingPlan,
)


class SuperuserDashboardCrudTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser(
            username="superadmin",
            email="superadmin@example.com",
            password="superpass123",
        )
        self.client.force_login(self.superuser)
        self.dashboard_url = reverse("superuser_dashboard")

    def test_customer_crud_from_dashboard(self):
        create_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "customer_create",
                "customer-name": "Alice Johnson",
                "customer-email": "alice@example.com",
                "customer-phone": "9876543210",
                "customer-status": "active",
                "customer-password": "alicepass123",
            },
        )

        self.assertRedirects(create_response, f"{self.dashboard_url}#customersSection", fetch_redirect_response=False)
        customer = Customer.objects.get(email="alice@example.com")
        self.assertEqual(customer.name, "Alice Johnson")
        self.assertNotEqual(customer.password_hash, "alicepass123")

        original_hash = customer.password_hash
        update_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "customer_update",
                "record_id": customer.pk,
                "customer-name": "Alice Cooper",
                "customer-email": "alice@example.com",
                "customer-phone": "9123456789",
                "customer-status": "restricted",
                "customer-password": "",
            },
        )

        self.assertRedirects(update_response, f"{self.dashboard_url}#customersSection", fetch_redirect_response=False)
        customer.refresh_from_db()
        self.assertEqual(customer.name, "Alice Cooper")
        self.assertEqual(customer.phone, "9123456789")
        self.assertEqual(customer.status, "restricted")
        self.assertEqual(customer.password_hash, original_hash)

        delete_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "customer_delete",
                "record_id": customer.pk,
            },
        )

        self.assertRedirects(delete_response, f"{self.dashboard_url}#customersSection", fetch_redirect_response=False)
        self.assertFalse(Customer.objects.filter(pk=customer.pk).exists())

    def test_vendor_crud_from_dashboard(self):
        create_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "vendor_create",
                "vendor-business_name": "Rose Events",
                "vendor-owner_name": "Maya Patel",
                "vendor-email": "vendor@example.com",
                "vendor-phone": "9988776655",
                "vendor-subscription_id": "SUB-101",
                "vendor-status": "active",
                "vendor-password": "vendorpass123",
            },
        )

        self.assertRedirects(create_response, f"{self.dashboard_url}#vendorsSection", fetch_redirect_response=False)
        vendor = Vendor.objects.get(email="vendor@example.com")
        self.assertEqual(vendor.business_name, "Rose Events")
        self.assertNotEqual(vendor.password_hash, "vendorpass123")

        update_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "vendor_update",
                "record_id": vendor.pk,
                "vendor-business_name": "Rose Events Premium",
                "vendor-owner_name": "Maya Patel",
                "vendor-email": "vendor@example.com",
                "vendor-phone": "9000000001",
                "vendor-subscription_id": "SUB-202",
                "vendor-status": "disabled",
                "vendor-password": "newvendorpass456",
            },
        )

        self.assertRedirects(update_response, f"{self.dashboard_url}#vendorsSection", fetch_redirect_response=False)
        vendor.refresh_from_db()
        self.assertEqual(vendor.business_name, "Rose Events Premium")
        self.assertEqual(vendor.phone, "9000000001")
        self.assertEqual(vendor.subscription_id, "SUB-202")
        self.assertEqual(vendor.status, "disabled")
        self.assertNotEqual(vendor.password_hash, "newvendorpass456")

        delete_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "vendor_delete",
                "record_id": vendor.pk,
            },
        )

        self.assertRedirects(delete_response, f"{self.dashboard_url}#vendorsSection", fetch_redirect_response=False)
        self.assertFalse(Vendor.objects.filter(pk=vendor.pk).exists())

    def test_customer_story_crud_from_dashboard_updates_landing_scroll(self):
        create_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "story_create",
                "story-title": "A Palace Wedding",
                "story-description": "A warm family celebration across three days.",
                "story-customer_name": "Asha and Kabir",
                "story-category": "luxury",
            },
        )

        self.assertRedirects(create_response, f"{self.dashboard_url}#storiesSection", fetch_redirect_response=False)
        story = CustomerStory.objects.get(title="A Palace Wedding")
        self.assertEqual(story.customer_name, "Asha and Kabir")
        self.assertEqual(story.category, "luxury")

        landing_response = Client().get(reverse("customer_page"))
        self.assertContains(landing_response, 'id="storyTrack"', html=False)
        self.assertContains(landing_response, "A Palace Wedding")
        self.assertContains(landing_response, "Asha and Kabir")

        update_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "story_update",
                "record_id": story.pk,
                "story-title": "A Garden Wedding",
                "story-description": "A quieter celebration with close friends.",
                "story-customer_name": "Asha and Kabir",
                "story-category": "traditional",
            },
        )

        self.assertRedirects(update_response, f"{self.dashboard_url}#storiesSection", fetch_redirect_response=False)
        story.refresh_from_db()
        self.assertEqual(story.title, "A Garden Wedding")
        self.assertEqual(story.category, "traditional")

        delete_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "story_delete",
                "record_id": story.pk,
            },
        )

        self.assertRedirects(delete_response, f"{self.dashboard_url}#storiesSection", fetch_redirect_response=False)
        self.assertFalse(CustomerStory.objects.filter(pk=story.pk).exists())

    def test_gifting_product_supports_multiple_images_and_preview_selection(self):
        first_image = SimpleUploadedFile(
            "box.jpg",
            b"first-image",
            content_type="image/jpeg",
        )
        second_image = SimpleUploadedFile(
            "box-preview.jpg",
            b"second-image",
            content_type="image/jpeg",
        )

        create_response = self.client.post(
            self.dashboard_url,
            {
                "dashboard_action": "gifting_product_create",
                "gifting_product-name": "Wedding Box",
                "gifting_product-price": "499.00",
                "gifting_product-minimum_order_quantity": "25",
                "gifting_product-is_active": "on",
                "gifting_product-images": [first_image, second_image],
                "gifting_product-new_preview_index": "1",
            },
        )

        self.assertRedirects(create_response, f"{self.dashboard_url}#giftingProductsSection", fetch_redirect_response=False)
        product = GiftingProduct.objects.get(name="Wedding Box")
        product_images = list(product.catalog_images.order_by("sort_order", "id"))
        self.assertEqual(len(product_images), 2)
        self.assertFalse(product_images[0].is_customization_preview)
        self.assertTrue(product_images[1].is_customization_preview)

        customer = Customer.objects.create(
            name="Asha",
            email="asha-gifting@example.com",
            phone="9999999999",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = customer.pk
        session["account_email"] = customer.email
        session["display_name"] = customer.name
        session.save()

        response = self.client.get(reverse("gifting_product_customize", args=[product.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-gifting-gallery-image', html=False)
        self.assertContains(response, 'data-is-preview="true"', html=False)
        self.assertContains(response, "Customization Preview")
        self.assertContains(response, 'data-gifting-range="textX"', html=False)
        self.assertContains(response, 'value="50" data-gifting-range="textX"', html=False)
        self.assertContains(response, 'value="50" data-gifting-range="textY"', html=False)
        self.assertContains(response, 'value="42" data-gifting-range="textSize"', html=False)
        self.assertContains(response, 'name="text_x" value="50"', html=False)
        self.assertContains(response, 'name="text_y" value="50"', html=False)
        self.assertContains(response, 'name="text_size" value="42"', html=False)
        self.assertContains(response, product_images[0].image.url)
        self.assertContains(response, product_images[1].image.url)


    def test_superuser_dashboard_module_searches_filter_records(self):
        matching_customer = Customer.objects.create(
            name="Anika Rao",
            email="anika@example.com",
            phone="5550001111",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        other_customer = Customer.objects.create(
            name="Beena Shah",
            email="beena@example.com",
            phone="5550002222",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="pending",
        )
        Vendor.objects.create(
            business_name="Jaipur Palace Events",
            owner_name="Kabir",
            email="palace@example.com",
            phone="7000000001",
            subscription_id="SUB-PALACE",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        Vendor.objects.create(
            business_name="Coastal Decor",
            owner_name="Riya",
            email="coastal@example.com",
            phone="7000000002",
            subscription_id="SUB-COAST",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="pending",
        )
        CustomerStory.objects.create(
            title="Palace Wedding",
            description="A royal celebration with family.",
            customer_name="Anika Rao",
            category="luxury",
        )
        CustomerStory.objects.create(
            title="Beach Wedding",
            description="A coastal celebration.",
            customer_name="Beena Shah",
            category="destination",
        )
        GiftingProduct.objects.create(
            name="Royal Welcome Box",
            price="999.00",
            minimum_order_quantity=25,
            is_active=False,
        )
        GiftingProduct.objects.create(
            name="Garden Hamper",
            price="499.00",
            minimum_order_quantity=10,
            is_active=True,
        )
        WeddingPlan.objects.create(
            customer=matching_customer,
            wedding_date=date(2026, 12, 10),
            location="Jaipur",
            food_preference="veg",
            special_requirements="Need royal decor and photographer.",
        )
        WeddingPlan.objects.create(
            customer=other_customer,
            wedding_date=date(2026, 11, 4),
            location="Goa",
            food_preference="both",
            special_requirements="Beach ceremony.",
        )

        story_response = self.client.get(self.dashboard_url, {"stories_q": "palace"})
        customer_response = self.client.get(self.dashboard_url, {"customers_q": "5550001111"})
        vendor_response = self.client.get(self.dashboard_url, {"vendors_q": "palace events"})
        product_response = self.client.get(self.dashboard_url, {"products_q": "hidden"})
        plan_response = self.client.get(self.dashboard_url, {"plans_q": "jaipur"})

        self.assertEqual([story.title for story in story_response.context["stories"]], ["Palace Wedding"])
        self.assertEqual([customer.email for customer in customer_response.context["customers"]], [matching_customer.email])
        self.assertEqual([vendor.business_name for vendor in vendor_response.context["vendors"]], ["Jaipur Palace Events"])
        self.assertEqual([product.name for product in product_response.context["gifting_products"]], ["Royal Welcome Box"])
        self.assertEqual([plan.location for plan in plan_response.context["plans"]], ["Jaipur"])


class AdminDashboardAccessTests(TestCase):
    def setUp(self):
        self.admin_url = reverse("admin_home_view")
        self.superuser = User.objects.create_superuser(
            username="superadmin",
            email="superadmin@example.com",
            password="superpass123",
        )

    def test_admin_root_requires_admin_login(self):
        response = self.client.get(self.admin_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin Login")

    def test_admin_root_renders_dashboard_for_logged_in_superuser(self):
        self.client.force_login(self.superuser)

        response = self.client.get(self.admin_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Super Admin Workspace")

    def test_admin_login_accepts_superuser_email(self):
        response = self.client.post(
            self.admin_url,
            {
                "identifier": self.superuser.email,
                "password": "superpass123",
                "admin_only": "1",
                "action": "login",
            },
        )

        self.assertRedirects(response, reverse("superuser_dashboard"), fetch_redirect_response=False)


class SupportChatTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser(
            username="superadmin",
            email="superadmin@example.com",
            password="superpass123",
        )
        self.customer = Customer.objects.create(
            name="Asha",
            email="asha@example.com",
            phone="9999999999",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        self.other_customer = Customer.objects.create(
            name="Riya",
            email="riya@example.com",
            phone="8888888888",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        self.vendor = Vendor.objects.create(
            business_name="Rose Events",
            owner_name="Meera",
            email="vendor@example.com",
            phone="7777777777",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            subscription_id="SUB-100",
            status="active",
        )
        self.customer_client = Client()
        self.other_customer_client = Client()
        self.vendor_client = Client()
        self.admin_client = Client()
        self.admin_client.force_login(self.superuser)
        self._authenticate_customer(self.customer_client, self.customer)
        self._authenticate_customer(self.other_customer_client, self.other_customer)
        self._authenticate_vendor(self.vendor_client, self.vendor)

    def _authenticate_customer(self, client, customer):
        session = client.session
        session["account_role"] = "customer"
        session["account_id"] = customer.pk
        session["account_email"] = customer.email
        session["display_name"] = customer.name
        session.save()

    def _authenticate_vendor(self, client, vendor):
        session = client.session
        session["account_role"] = "vendor"
        session["account_id"] = vendor.pk
        session["account_email"] = vendor.email
        session["display_name"] = vendor.owner_name
        session.save()

    def test_customer_history_endpoint_creates_conversation_and_widget_renders(self):
        page_response = self.customer_client.get(reverse("customer_page"))
        history_response = self.customer_client.get(reverse("support_chat_history"))

        self.assertEqual(page_response.status_code, 200)
        self.assertContains(page_response, "data-support-chat-widget", html=False)
        self.assertEqual(history_response.status_code, 200)
        self.assertEqual(history_response.json()["unread_count"], 0)

        conversation = SupportConversation.objects.get(customer=self.customer)
        self.assertEqual(conversation.assigned_admin, self.superuser)
        self.assertTrue(
            SupportConversationParticipant.objects.filter(
                conversation=conversation,
                customer=self.customer,
            ).exists()
        )
        self.assertTrue(
            SupportConversationParticipant.objects.filter(
                conversation=conversation,
                admin_user=self.superuser,
            ).exists()
        )

    def test_customer_message_appears_in_superadmin_inbox_with_unread_count(self):
        send_response = self.customer_client.post(
            reverse("support_chat_send"),
            {"message": "Can you help me with my venue shortlist?"},
        )
        inbox_response = self.admin_client.get(reverse("support_admin_conversation_list"))

        self.assertEqual(send_response.status_code, 201)
        self.assertEqual(SupportMessage.objects.count(), 1)
        self.assertEqual(inbox_response.status_code, 200)
        inbox_payload = inbox_response.json()
        self.assertEqual(inbox_payload["unread_count"], 1)
        self.assertEqual(len(inbox_payload["conversations"]), 1)
        self.assertEqual(inbox_payload["conversations"][0]["customer"]["email"], self.customer.email)
        self.assertEqual(inbox_payload["conversations"][0]["unread_count"], 1)
        notification = SupportAdminNotification.objects.get(recipient_admin=self.superuser)
        self.assertFalse(notification.is_read)
        self.assertEqual(notification.conversation.customer, self.customer)
        self.assertEqual(notification.title, "New message from Asha")
        self.assertContains(
            self.admin_client.get(reverse("superuser_dashboard")),
            "data-support-admin-panel",
            html=False,
        )
        self.assertContains(
            self.admin_client.get(reverse("superuser_dashboard")),
            "data-support-notifications",
            html=False,
        )

    def test_vendor_message_appears_in_separate_superadmin_vendor_inbox(self):
        vendor_page_response = self.vendor_client.get(reverse("vendor_page"))
        send_response = self.vendor_client.post(
            reverse("vendor_support_chat_send"),
            {"message": "Can superadmin review my profile approval?"},
        )
        inbox_response = self.admin_client.get(reverse("vendor_support_admin_conversation_list"))
        dashboard_response = self.admin_client.get(reverse("superuser_dashboard"))

        self.assertEqual(vendor_page_response.status_code, 200)
        self.assertContains(vendor_page_response, "data-vendor-support-panel", html=False)
        self.assertEqual(send_response.status_code, 201)
        self.assertEqual(SupportMessage.objects.count(), 1)
        conversation = SupportConversation.objects.get(vendor=self.vendor)
        self.assertIsNone(conversation.customer)
        self.assertEqual(inbox_response.status_code, 200)
        inbox_payload = inbox_response.json()
        self.assertEqual(inbox_payload["unread_count"], 1)
        self.assertEqual(len(inbox_payload["conversations"]), 1)
        self.assertEqual(inbox_payload["conversations"][0]["conversation_kind"], "vendor")
        self.assertEqual(inbox_payload["conversations"][0]["vendor"]["email"], self.vendor.email)
        self.assertContains(dashboard_response, "vendorSupportInboxSection", html=False)
        self.assertContains(dashboard_response, 'data-conversation-kind="vendor"', html=False)

    def test_superadmin_reply_persists_and_vendor_can_mark_it_read(self):
        self.vendor_client.post(
            reverse("vendor_support_chat_send"),
            {"message": "Please review my vendor listing."},
        )
        conversation = SupportConversation.objects.get(vendor=self.vendor)

        reply_response = self.admin_client.post(
            reverse("vendor_support_admin_conversation_send", args=[conversation.pk]),
            {"message": "Your listing looks good. We will review it shortly."},
        )
        history_response = self.vendor_client.get(reverse("vendor_support_chat_history"))
        mark_read_response = self.vendor_client.post(reverse("vendor_support_chat_mark_read"))

        self.assertEqual(reply_response.status_code, 201)
        self.assertEqual(SupportMessage.objects.count(), 2)
        latest_message = SupportMessage.objects.order_by("-created_at", "-pk").first()
        self.assertEqual(latest_message.sender_role, "superadmin")
        self.assertEqual(latest_message.recipient_role, "vendor")
        self.assertEqual(latest_message.recipient_vendor, self.vendor)
        self.assertEqual(history_response.json()["unread_count"], 1)
        self.assertEqual(mark_read_response.status_code, 200)
        self.assertEqual(mark_read_response.json()["unread_count"], 0)
        latest_message.refresh_from_db()
        self.assertTrue(latest_message.is_read)

    def test_superadmin_notifications_can_be_listed_and_marked_read(self):
        self.customer_client.post(
            reverse("support_chat_send"),
            {"message": "Please review my latest venue question."},
        )
        notification = SupportAdminNotification.objects.get(recipient_admin=self.superuser)

        list_response = self.admin_client.get(reverse("support_admin_notifications"))
        mark_response = self.admin_client.post(
            reverse("support_admin_notification_mark", args=[notification.pk]),
            {"is_read": "1"},
        )
        notification.refresh_from_db()
        unread_response = self.admin_client.post(
            reverse("support_admin_notification_mark", args=[notification.pk]),
            {"is_read": "0"},
        )

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(list_response.json()["unread_count"], 1)
        self.assertEqual(list_response.json()["notifications"][0]["conversation_id"], notification.conversation_id)
        self.assertEqual(mark_response.status_code, 200)
        self.assertEqual(mark_response.json()["unread_count"], 0)
        self.assertTrue(notification.is_read)
        self.assertIsNotNone(notification.read_at)
        self.assertEqual(unread_response.status_code, 200)
        self.assertEqual(unread_response.json()["unread_count"], 1)

    def test_marking_support_thread_read_marks_related_notifications(self):
        self.customer_client.post(
            reverse("support_chat_send"),
            {"message": "I need help with gifting."},
        )
        conversation = SupportConversation.objects.get(customer=self.customer)
        notification = SupportAdminNotification.objects.get(recipient_admin=self.superuser)

        response = self.admin_client.post(
            reverse("support_admin_conversation_mark_read", args=[conversation.pk]),
        )

        self.assertEqual(response.status_code, 200)
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)

    def test_superadmin_support_inbox_can_search_customer_identity_fields(self):
        self.customer_client.post(
            reverse("support_chat_send"),
            {"message": "Can you help me with my venue shortlist?"},
        )
        self.other_customer_client.post(
            reverse("support_chat_send"),
            {"message": "I need gifting help."},
        )

        name_response = self.admin_client.get(
            reverse("support_admin_conversation_list"),
            {"q": "asha"},
        )
        phone_response = self.admin_client.get(
            reverse("support_admin_conversation_list"),
            {"q": "8888"},
        )
        email_response = self.admin_client.get(
            reverse("support_admin_conversation_list"),
            {"q": "riya@example.com"},
        )

        self.assertEqual(name_response.status_code, 200)
        self.assertEqual(
            [item["customer"]["email"] for item in name_response.json()["conversations"]],
            [self.customer.email],
        )
        self.assertEqual(
            [item["customer"]["phone"] for item in phone_response.json()["conversations"]],
            [self.other_customer.phone],
        )
        self.assertEqual(
            [item["customer"]["email"] for item in email_response.json()["conversations"]],
            [self.other_customer.email],
        )

    def test_superadmin_reply_persists_and_customer_can_mark_it_read(self):
        self.customer_client.post(
            reverse("support_chat_send"),
            {"message": "I need gifting help."},
        )
        conversation = SupportConversation.objects.get(customer=self.customer)

        reply_response = self.admin_client.post(
            reverse("support_admin_conversation_send", args=[conversation.pk]),
            {"message": "Absolutely, I can help with gifting options."},
        )
        history_response = self.customer_client.get(reverse("support_chat_history"))
        mark_read_response = self.customer_client.post(reverse("support_chat_mark_read"))

        self.assertEqual(reply_response.status_code, 201)
        self.assertEqual(SupportMessage.objects.count(), 2)
        latest_message = SupportMessage.objects.order_by("-created_at", "-pk").first()
        self.assertEqual(latest_message.sender_role, "superadmin")
        self.assertEqual(history_response.json()["unread_count"], 1)
        self.assertEqual(mark_read_response.status_code, 200)
        self.assertEqual(mark_read_response.json()["unread_count"], 0)
        latest_message.refresh_from_db()
        self.assertTrue(latest_message.is_read)

    def test_customer_cannot_access_superadmin_support_api(self):
        response = self.customer_client.get(reverse("support_admin_conversation_list"))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"], "Superadmin access required.")

    def test_support_message_can_include_attachment_and_enforces_access(self):
        attachment = SimpleUploadedFile(
            "timeline.pdf",
            b"%PDF-1.4 wedding timeline",
            content_type="application/pdf",
        )

        send_response = self.customer_client.post(
            reverse("support_chat_send"),
            {"message": "", "attachments": attachment},
        )

        self.assertEqual(send_response.status_code, 201)
        message = SupportMessage.objects.get()
        saved_attachment = SupportMessageAttachment.objects.get(message=message)
        payload_attachment = send_response.json()["message"]["attachments"][0]
        self.assertEqual(message.body, "")
        self.assertEqual(saved_attachment.original_name, "timeline.pdf")
        self.assertEqual(payload_attachment["name"], "timeline.pdf")
        self.assertEqual(payload_attachment["download_url"], reverse("support_message_attachment_download", args=[saved_attachment.pk]))

        customer_download = self.customer_client.get(payload_attachment["download_url"])
        admin_download = self.admin_client.get(payload_attachment["download_url"])
        other_customer_download = self.other_customer_client.get(payload_attachment["download_url"])
        direct_media_response = self.customer_client.get(saved_attachment.file.url)

        self.assertEqual(customer_download.status_code, 200)
        self.assertEqual(admin_download.status_code, 200)
        self.assertEqual(other_customer_download.status_code, 403)
        self.assertEqual(direct_media_response.status_code, 404)

    @override_settings(SUPPORT_ATTACHMENT_MAX_BYTES=8)
    def test_support_attachment_validation_rejects_disallowed_or_large_files(self):
        large_attachment = SimpleUploadedFile(
            "notes.txt",
            b"too-large",
            content_type="text/plain",
        )
        large_response = self.customer_client.post(
            reverse("support_chat_send"),
            {"message": "", "attachments": large_attachment},
        )

        blocked_attachment = SimpleUploadedFile(
            "script.exe",
            b"x",
            content_type="application/octet-stream",
        )
        blocked_response = self.customer_client.post(
            reverse("support_chat_send"),
            {"message": "", "attachments": blocked_attachment},
        )

        self.assertEqual(large_response.status_code, 400)
        self.assertIn("notes.txt must be", large_response.json()["error"])
        self.assertEqual(blocked_response.status_code, 400)
        self.assertIn("not an allowed file type", blocked_response.json()["error"])

class SignupTests(TestCase):
    def test_login_page_links_to_customer_and_vendor_signup_routes(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'href="{reverse("customer_signup")}?action=customer_signup"', html=False)
        self.assertContains(response, f'href="{reverse("vendor_signup")}?action=vendor_signup"', html=False)

    def test_signup_pages_link_back_to_login_route(self):
        customer_response = self.client.get(f"{reverse('customer_signup')}?action=customer_signup")
        vendor_response = self.client.get(f"{reverse('vendor_signup')}?action=vendor_signup")

        self.assertEqual(customer_response.status_code, 200)
        self.assertEqual(vendor_response.status_code, 200)
        self.assertContains(customer_response, f'href="{reverse("login")}"', html=False)
        self.assertContains(vendor_response, f'href="{reverse("login")}"', html=False)

    def test_customer_signup_creates_account_immediately(self):
        signup_url = reverse("customer_signup")
        raw_password = "AshaSecurePass123!"

        response = self.client.post(
            signup_url,
            {
                "name": "Asha",
                "email": "asha@example.com",
                "phone": "9999999999",
                "password": raw_password,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Customer Signup Successful")
        customer = Customer.objects.get(email="asha@example.com")
        self.assertTrue(check_password(raw_password, customer.password_hash))

    def test_vendor_signup_creates_account_immediately(self):
        signup_url = reverse("vendor_signup")
        raw_password = "VendorSecurePass123!"

        response = self.client.post(
            signup_url,
            {
                "business_name": "Blue Venue",
                "owner_name": "Riya",
                "email": "riya@example.com",
                "phone": "8888888888",
                "subscription_id": "SUB-100",
                "password": raw_password,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Vendor Signup Successful")
        vendor = Vendor.objects.get(email="riya@example.com")
        self.assertTrue(check_password(raw_password, vendor.password_hash))


class SessionPersistenceTests(TestCase):
    def setUp(self):
        self.vendor = Vendor.objects.create(
            business_name="Rose Events",
            owner_name="Maya Patel",
            email="vendor@example.com",
            phone="9988776655",
            subscription_id="SUB-101",
            password_hash=hashlib.sha256("vendorpass123".encode()).hexdigest(),
            status="active",
        )
        self.customer = Customer.objects.create(
            name="Asha",
            email="asha@example.com",
            phone="9999999999",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        self.superuser = User.objects.create_superuser(
            username="superadmin",
            email="superadmin@example.com",
            password="superpass123",
        )

    def test_vendor_login_sets_persistent_session(self):
        response = self.client.post(
            reverse("login"),
            {
                "identifier": self.vendor.email,
                "password": "vendorpass123",
            },
        )

        self.assertRedirects(response, reverse("vendor_page"), fetch_redirect_response=False)
        self.assertEqual(self.client.session.get_expire_at_browser_close(), False)
        self.assertTrue(self.client.session.session_key)

    def test_customer_login_sets_persistent_session(self):
        response = self.client.post(
            reverse("login"),
            {
                "identifier": self.customer.email,
                "password": "secret123",
            },
        )

        self.assertRedirects(response, reverse("customer_page"), fetch_redirect_response=False)
        self.assertEqual(self.client.session.get_expire_at_browser_close(), False)
        self.assertTrue(self.client.session.session_key)

    def test_superuser_login_sets_persistent_session(self):
        response = self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
            },
        )

        self.assertRedirects(response, reverse("superuser_dashboard"), fetch_redirect_response=False)
        self.assertEqual(self.client.session.get_expire_at_browser_close(), False)
        self.assertTrue(self.client.session.session_key)

    def test_vendor_stays_logged_in_after_page_refresh(self):
        self.client.post(
            reverse("login"),
            {
                "identifier": self.vendor.email,
                "password": "vendorpass123",
            },
        )

        first_response = self.client.get(reverse("vendor_page"))
        second_response = self.client.get(reverse("vendor_page"))

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        self.assertContains(second_response, "Vendor Dashboard")

    def test_vendor_refreshing_login_route_redirects_back_to_dashboard(self):
        self.client.post(
            reverse("login"),
            {
                "identifier": self.vendor.email,
                "password": "vendorpass123",
            },
        )

        response = self.client.get(reverse("login"))

        self.assertRedirects(response, reverse("vendor_page"), fetch_redirect_response=False)

    def test_vendor_session_takes_priority_over_superuser_auth_state(self):
        self.client.force_login(self.superuser)
        session = self.client.session
        session["account_role"] = "vendor"
        session["account_id"] = self.vendor.pk
        session["account_email"] = self.vendor.email
        session["display_name"] = self.vendor.owner_name
        session.save()

        login_route_response = self.client.get(reverse("login"))
        vendor_page_response = self.client.get(reverse("vendor_page"))

        self.assertRedirects(login_route_response, reverse("vendor_page"), fetch_redirect_response=False)
        self.assertEqual(vendor_page_response.status_code, 200)
        self.assertFalse(vendor_page_response.context["is_superuser"])
        self.assertContains(vendor_page_response, self.vendor.owner_name)
        self.assertNotContains(vendor_page_response, self.superuser.username)

    def test_customer_session_takes_priority_over_superuser_auth_state(self):
        self.client.force_login(self.superuser)
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

        login_route_response = self.client.get(reverse("login"))
        customer_page_response = self.client.get(reverse("customer_page"))

        self.assertRedirects(login_route_response, reverse("customer_page"), fetch_redirect_response=False)
        self.assertEqual(customer_page_response.status_code, 200)
        self.assertFalse(customer_page_response.context["is_superuser"])
        self.assertContains(customer_page_response, "customer-home-body")
        self.assertContains(customer_page_response, 'id="storyTrack"', html=False)
        self.assertNotContains(customer_page_response, self.superuser.username)

    def test_customer_stays_logged_in_after_page_refresh(self):
        self.client.post(
            reverse("login"),
            {
                "identifier": self.customer.email,
                "password": "secret123",
            },
        )

        first_response = self.client.get(reverse("customer_page"))
        second_response = self.client.get(reverse("customer_page"))

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        self.assertContains(second_response, 'id="storyTrack"', html=False)

    def test_superuser_stays_logged_in_after_page_refresh(self):
        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
            },
        )

        first_response = self.client.get(reverse("superuser_dashboard"))
        second_response = self.client.get(reverse("superuser_dashboard"))

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        self.assertContains(second_response, "Super Admin Workspace")

    def test_superuser_refreshing_login_route_redirects_back_to_dashboard(self):
        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
            },
        )

        response = self.client.get(reverse("login"))

        self.assertRedirects(response, reverse("superuser_dashboard"), fetch_redirect_response=False)

    def test_superuser_logout_clears_current_tab_session(self):
        admin_tab_id = "admin-tab"

        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
                "tab_id": admin_tab_id,
            },
        )

        logout_response = self.client.post(
            reverse("logout"),
            {
                "tab_id": admin_tab_id,
            },
        )
        dashboard_response = self.client.get(f"{reverse('superuser_dashboard')}?tab_id={admin_tab_id}")

        self.assertRedirects(
            logout_response,
            f"{reverse('login')}?tab_id={admin_tab_id}",
            fetch_redirect_response=False,
        )
        admin_dashboard_url = f"{reverse('superuser_dashboard')}?tab_id={admin_tab_id}"
        expected_dashboard_redirect = f"{reverse('login')}?{urlencode({'tab_id': admin_tab_id, 'next': admin_dashboard_url})}"
        self.assertRedirects(dashboard_response, expected_dashboard_redirect, fetch_redirect_response=False)

    def test_superuser_dashboard_renders_logout_with_current_tab_id(self):
        admin_tab_id = "admin-tab"

        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
                "tab_id": admin_tab_id,
            },
        )

        response = self.client.get(f"{reverse('superuser_dashboard')}?tab_id={admin_tab_id}")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="tab_id" value="admin-tab"', html=False)

    def test_superuser_logout_keeps_other_admin_tab_active(self):
        first_tab_id = "admin-tab-1"
        second_tab_id = "admin-tab-2"

        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
                "tab_id": first_tab_id,
            },
        )
        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
                "tab_id": second_tab_id,
            },
        )

        logout_response = self.client.post(
            reverse("logout"),
            {
                "tab_id": first_tab_id,
            },
        )
        first_tab_response = self.client.get(f"{reverse('superuser_dashboard')}?tab_id={first_tab_id}")
        second_tab_response = self.client.get(f"{reverse('superuser_dashboard')}?tab_id={second_tab_id}")

        self.assertRedirects(
            logout_response,
            f"{reverse('login')}?tab_id={first_tab_id}",
            fetch_redirect_response=False,
        )
        first_tab_dashboard_url = f"{reverse('superuser_dashboard')}?tab_id={first_tab_id}"
        expected_first_tab_redirect = f"{reverse('login')}?{urlencode({'tab_id': first_tab_id, 'next': first_tab_dashboard_url})}"
        self.assertRedirects(first_tab_response, expected_first_tab_redirect, fetch_redirect_response=False)
        self.assertEqual(second_tab_response.status_code, 200)
        self.assertContains(second_tab_response, "Super Admin Workspace")

    def test_superuser_logout_without_tab_id_logs_out_globally(self):
        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
                "tab_id": "admin-tab",
            },
        )

        dashboard_response = self.client.get(reverse("superuser_dashboard"))
        self.assertEqual(dashboard_response.status_code, 200)

        logout_response = self.client.post(reverse("logout"))
        login_response = self.client.get(reverse("login"))
        post_logout_dashboard_response = self.client.get(reverse("superuser_dashboard"))

        self.assertRedirects(logout_response, reverse("login"), fetch_redirect_response=False)
        self.assertEqual(login_response.status_code, 200)
        expected_post_logout_redirect = f"{reverse('login')}?{urlencode({'next': reverse('superuser_dashboard')})}"
        self.assertRedirects(post_logout_dashboard_response, expected_post_logout_redirect, fetch_redirect_response=False)

    def test_customer_and_superuser_roles_remain_isolated_across_tabs(self):
        admin_tab_id = "admin-tab"
        customer_tab_id = "customer-tab"

        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
                "tab_id": admin_tab_id,
            },
        )
        self.client.post(
            reverse("login"),
            {
                "identifier": self.customer.email,
                "password": "secret123",
                "tab_id": customer_tab_id,
            },
        )

        customer_response = self.client.get(f"{reverse('customer_page')}?tab_id={customer_tab_id}")
        admin_response = self.client.get(f"{reverse('superuser_dashboard')}?tab_id={admin_tab_id}")

        self.assertEqual(customer_response.status_code, 200)
        self.assertEqual(admin_response.status_code, 200)
        self.assertFalse(customer_response.context["is_superuser"])
        self.assertContains(customer_response, 'id="storyTrack"', html=False)
        self.assertContains(admin_response, "Super Admin Workspace")

    def test_vendor_and_superuser_roles_remain_isolated_across_tabs(self):
        admin_tab_id = "admin-tab"
        vendor_tab_id = "vendor-tab"

        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
                "tab_id": admin_tab_id,
            },
        )
        self.client.post(
            reverse("login"),
            {
                "identifier": self.vendor.email,
                "password": "vendorpass123",
                "tab_id": vendor_tab_id,
            },
        )

        vendor_response = self.client.get(f"{reverse('vendor_page')}?tab_id={vendor_tab_id}")
        admin_response = self.client.get(f"{reverse('superuser_dashboard')}?tab_id={admin_tab_id}")

        self.assertEqual(vendor_response.status_code, 200)
        self.assertEqual(admin_response.status_code, 200)
        self.assertFalse(vendor_response.context["is_superuser"])
        self.assertContains(vendor_response, self.vendor.owner_name)
        self.assertContains(admin_response, "Super Admin Workspace")

    def test_admin_dashboard_requires_superuser_role_for_current_tab(self):
        vendor_tab_id = "vendor-tab"

        self.client.post(
            reverse("login"),
            {
                "identifier": self.superuser.username,
                "password": "superpass123",
                "tab_id": "admin-tab",
            },
        )
        self.client.post(
            reverse("login"),
            {
                "identifier": self.vendor.email,
                "password": "vendorpass123",
                "tab_id": vendor_tab_id,
            },
        )

        response = self.client.get(f"{reverse('superuser_dashboard')}?tab_id={vendor_tab_id}")

        vendor_tab_dashboard_url = f"{reverse('superuser_dashboard')}?tab_id={vendor_tab_id}"
        expected_redirect = f"{reverse('access_denied')}?{urlencode({'tab_id': vendor_tab_id, 'next': vendor_tab_dashboard_url})}"
        self.assertRedirects(response, expected_redirect, fetch_redirect_response=False)


class SecurityHardeningTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            name="Asha",
            email="asha@example.com",
            phone="9999999999",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        self.vendor = Vendor.objects.create(
            business_name="Rose Events",
            owner_name="Maya Patel",
            email="vendor@example.com",
            phone="9988776655",
            subscription_id="SUB-101",
            password_hash=hashlib.sha256("vendorpass123".encode()).hexdigest(),
            status="active",
        )

    def test_login_rotates_session_key_to_reduce_session_fixation_risk(self):
        session = self.client.session
        session["pre_auth_marker"] = "anonymous"
        session.save()
        original_session_key = session.session_key

        response = self.client.post(
            reverse("login"),
            {
                "identifier": self.vendor.email,
                "password": "vendorpass123",
            },
        )

        self.assertRedirects(response, reverse("vendor_page"), fetch_redirect_response=False)
        self.assertNotEqual(self.client.session.session_key, original_session_key)

    def test_protected_pages_disable_browser_caching(self):
        session = self.client.session
        session["account_role"] = "vendor"
        session["account_id"] = self.vendor.pk
        session["account_email"] = self.vendor.email
        session["display_name"] = self.vendor.owner_name
        session.save()

        response = self.client.get(reverse("vendor_page"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])

    @override_settings(AUTH_IDLE_TIMEOUT_SECONDS=1)
    def test_inactive_session_expires_and_shows_login_message(self):
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session["last_activity_at"] = 0
        session.save()

        response = self.client.get(reverse("customer_page"))
        login_response = self.client.get(reverse("login"))

        expected_redirect = f"{reverse('login')}?{urlencode({'next': reverse('customer_page')})}"
        self.assertRedirects(response, expected_redirect, fetch_redirect_response=False)
        self.assertContains(login_response, "Your session expired because of inactivity")

    def test_authenticated_vendor_cannot_open_customer_route_by_url(self):
        session = self.client.session
        session["account_role"] = "vendor"
        session["account_id"] = self.vendor.pk
        session["account_email"] = self.vendor.email
        session["display_name"] = self.vendor.owner_name
        session.save()

        response = self.client.get(reverse("customer_page"))

        expected_redirect = f"{reverse('access_denied')}?{urlencode({'next': reverse('customer_page')})}"
        self.assertRedirects(response, expected_redirect, fetch_redirect_response=False)


class VendorPhotoDashboardTests(TestCase):
    def setUp(self):
        self.vendor = Vendor.objects.create(
            business_name="Rose Events",
            owner_name="Maya Patel",
            email="vendor@example.com",
            phone="9988776655",
            subscription_id="SUB-101",
            password_hash=hashlib.sha256("vendorpass123".encode()).hexdigest(),
            status="active",
        )
        self.other_vendor = Vendor.objects.create(
            business_name="Blue Lotus Weddings",
            owner_name="Riya Sharma",
            email="othervendor@example.com",
            phone="9000000001",
            subscription_id="SUB-202",
            password_hash=hashlib.sha256("vendorpass456".encode()).hexdigest(),
            status="active",
        )
        session = self.client.session
        session["account_role"] = "vendor"
        session["account_id"] = self.vendor.pk
        session["account_email"] = self.vendor.email
        session["display_name"] = self.vendor.owner_name
        session.save()
        self.vendor_page_url = reverse("vendor_page")

    def _create_photo(self, vendor, name="venue.jpg"):
        return VendorPhoto.objects.create(vendor=vendor, image=f"vendor_photos/{name}")

    @patch("django.db.models.fields.files.FieldFile.delete")
    def test_vendor_can_delete_own_uploaded_photo_and_file(self, mock_delete):
        photo = self._create_photo(self.vendor)

        response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_photo_action": "delete",
                "photo_id": photo.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "was deleted permanently")
        self.assertFalse(VendorPhoto.objects.filter(pk=photo.pk).exists())
        mock_delete.assert_called_once_with(save=False)

    @patch("django.db.models.fields.files.FieldFile.delete")
    def test_vendor_cannot_delete_another_vendors_photo(self, mock_delete):
        photo = self._create_photo(self.other_vendor, name="other-vendor.jpg")

        response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_photo_action": "delete",
                "photo_id": photo.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "could not be found or you do not have permission")
        self.assertTrue(VendorPhoto.objects.filter(pk=photo.pk).exists())
        mock_delete.assert_not_called()


class VendorCalendarDashboardTests(TestCase):
    def setUp(self):
        self.vendor = Vendor.objects.create(
            business_name="Rose Events",
            owner_name="Maya Patel",
            email="vendor@example.com",
            phone="9988776655",
            subscription_id="SUB-101",
            password_hash=hashlib.sha256("vendorpass123".encode()).hexdigest(),
            status="active",
        )
        self.other_vendor = Vendor.objects.create(
            business_name="Blue Lotus Weddings",
            owner_name="Riya Sharma",
            email="othervendor@example.com",
            phone="9000000001",
            subscription_id="SUB-202",
            password_hash=hashlib.sha256("vendorpass456".encode()).hexdigest(),
            status="active",
        )
        session = self.client.session
        session["account_role"] = "vendor"
        session["account_id"] = self.vendor.pk
        session["account_email"] = self.vendor.email
        session["display_name"] = self.vendor.owner_name
        session.save()
        self.vendor_page_url = reverse("vendor_page")

    def test_vendor_page_renders_calendar_section(self):
        response = self.client.get(self.vendor_page_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Vendor Calendar")
        self.assertContains(response, "Customer Visibility")
        self.assertContains(response, "Selected dates")
        self.assertContains(response, reverse("logout"))
        self.assertContains(response, "Log Out")

    @patch("accounts.views.get_google_india_holidays_month")
    def test_vendor_page_renders_google_holiday_details(self, mock_get_google_india_holidays_month):
        mock_get_google_india_holidays_month.return_value = {
            "year": 2026,
            "month": 4,
            "month_label": "April 2026",
            "festivals": [
                {
                    "id": "ram-navami-2026",
                    "title": "Ram Navami",
                    "start_date": "2026-04-01",
                    "end_date": "2026-04-01",
                    "dates_in_month": ["2026-04-01"],
                    "display_date": "01 Apr 2026",
                    "display_range": "01 Apr 2026",
                    "source_type": "Public holiday",
                    "category": "Festival Day",
                    "detail": "Ram Navami is observed across India.",
                },
            ],
            "source": {
                "name": "Google Calendar - Holidays in India",
                "url": "https://calendar.google.com/example.ics",
            },
        }

        response = self.client.get(
            self.vendor_page_url,
            {
                "calendar_month": 4,
                "calendar_year": 2026,
                "selected_date": "2026-04-01",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "India Holiday Calendar")
        self.assertContains(response, "Ram Navami")
        self.assertContains(response, "1 holiday this month")

    def test_vendor_can_create_update_and_delete_calendar_event(self):
        create_response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_action": "save_event",
                "calendar_month": 5,
                "calendar_year": 2026,
                "calendar_selected_date": "2026-05-12",
                "event_title": "Wedding Booking",
                "event_details": "Reserved for a full-day destination wedding.",
            },
        )

        self.assertEqual(create_response.status_code, 200)
        self.assertContains(create_response, "was added for 12 May 2026")
        event = VendorCalendarEvent.objects.get(vendor=self.vendor, title="Wedding Booking")
        self.assertEqual(event.event_date.isoformat(), "2026-05-12")

        update_response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_action": "save_event",
                "event_id": event.pk,
                "calendar_month": 5,
                "calendar_year": 2026,
                "calendar_selected_date": "2026-05-12",
                "event_title": "Wedding Booking Finalized",
                "event_details": "Client approved the final booking and payment schedule.",
            },
        )

        self.assertEqual(update_response.status_code, 200)
        self.assertContains(update_response, "was updated for 12 May 2026")
        event.refresh_from_db()
        self.assertEqual(event.title, "Wedding Booking Finalized")

        delete_response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_action": "delete_event",
                "event_id": event.pk,
                "calendar_month": 5,
                "calendar_year": 2026,
                "calendar_selected_date": "2026-05-12",
            },
        )

        self.assertEqual(delete_response.status_code, 200)
        self.assertContains(delete_response, "was removed from 12 May 2026")
        self.assertFalse(VendorCalendarEvent.objects.filter(pk=event.pk).exists())

    def test_vendor_cannot_delete_another_vendors_calendar_event(self):
        event = VendorCalendarEvent.objects.create(
            vendor=self.other_vendor,
            event_date="2026-06-03",
            title="Other Vendor Event",
            details="Should stay protected.",
        )

        response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_action": "delete_event",
                "event_id": event.pk,
                "calendar_month": 6,
                "calendar_year": 2026,
                "calendar_selected_date": "2026-06-03",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "could not be found or you do not have permission to delete it")
        self.assertTrue(VendorCalendarEvent.objects.filter(pk=event.pk).exists())

    def test_vendor_can_toggle_availability_for_selected_date(self):
        add_response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_action": "toggle_availability",
                "calendar_month": 6,
                "calendar_year": 2026,
                "calendar_selected_date": "2026-06-10",
                "calendar_selected_dates": "2026-06-10",
            },
        )

        self.assertEqual(add_response.status_code, 200)
        self.assertContains(add_response, "Availability added for 1 selected date")
        self.assertTrue(
            VendorAvailability.objects.filter(
                vendor=self.vendor,
                available_date="2026-06-10",
            ).exists()
        )

        remove_response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_action": "toggle_availability",
                "calendar_month": 6,
                "calendar_year": 2026,
                "calendar_selected_date": "2026-06-10",
                "calendar_selected_dates": "2026-06-10",
            },
        )

        self.assertEqual(remove_response.status_code, 200)
        self.assertContains(remove_response, "Availability removed for 1 selected date")
        self.assertFalse(
            VendorAvailability.objects.filter(
                vendor=self.vendor,
                available_date="2026-06-10",
            ).exists()
        )

    def test_vendor_can_toggle_availability_for_multiple_selected_dates(self):
        add_response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_action": "toggle_availability",
                "calendar_month": 6,
                "calendar_year": 2026,
                "calendar_selected_date": "2026-06-10",
                "calendar_selected_dates": "2026-06-10,2026-06-12,2026-06-14",
            },
        )

        self.assertEqual(add_response.status_code, 200)
        self.assertContains(add_response, "Availability added for 3 selected dates")
        self.assertEqual(
            VendorAvailability.objects.filter(
                vendor=self.vendor,
                available_date__in=["2026-06-10", "2026-06-12", "2026-06-14"],
            ).count(),
            3,
        )

        remove_response = self.client.post(
            self.vendor_page_url,
            {
                "vendor_action": "toggle_availability",
                "calendar_month": 6,
                "calendar_year": 2026,
                "calendar_selected_date": "2026-06-10",
                "calendar_selected_dates": "2026-06-10,2026-06-12,2026-06-14",
            },
        )

        self.assertEqual(remove_response.status_code, 200)
        self.assertContains(remove_response, "Availability removed for 3 selected dates")
        self.assertFalse(
            VendorAvailability.objects.filter(
                vendor=self.vendor,
                available_date__in=["2026-06-10", "2026-06-12", "2026-06-14"],
            ).exists()
        )


class CustomerVendorMatchFlowTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            name="Asha",
            email="asha@example.com",
            phone="9999999999",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        self.available_vendor = Vendor.objects.create(
            business_name="Rose Events",
            owner_name="Maya Patel",
            email="vendor@example.com",
            phone="9988776655",
            subscription_id="SUB-101",
            password_hash=hashlib.sha256("vendorpass123".encode()).hexdigest(),
            status="active",
        )
        self.unavailable_vendor = Vendor.objects.create(
            business_name="Blue Lotus Weddings",
            owner_name="Riya Sharma",
            email="othervendor@example.com",
            phone="9000000001",
            subscription_id="SUB-202",
            password_hash=hashlib.sha256("vendorpass456".encode()).hexdigest(),
            status="active",
        )
        self.disabled_vendor = Vendor.objects.create(
            business_name="Closed Venue",
            owner_name="Sam Rao",
            email="disabled@example.com",
            phone="9000000002",
            subscription_id="SUB-303",
            password_hash=hashlib.sha256("vendorpass789".encode()).hexdigest(),
            status="disabled",
        )
        VendorAvailability.objects.create(
            vendor=self.available_vendor,
            available_date="2026-12-10",
        )
        VendorAvailability.objects.create(
            vendor=self.disabled_vendor,
            available_date="2026-12-10",
        )
        VendorPhoto.objects.create(
            vendor=self.available_vendor,
            image="vendor_photos/available.jpg",
        )
        VendorPhoto.objects.create(
            vendor=self.available_vendor,
            image="vendor_photos/available-2.jpg",
        )
        VendorPhoto.objects.create(
            vendor=self.unavailable_vendor,
            image="vendor_photos/unavailable.jpg",
        )
        VendorPhoto.objects.create(
            vendor=self.disabled_vendor,
            image="vendor_photos/disabled.jpg",
        )

        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

        self.search_url = reverse("customer_vendor_match_search")
        self.results_url = reverse("customer_vendor_matches")

    def test_customer_search_creates_booking_and_redirects_with_query_param(self):
        response = self.client.post(
            self.search_url,
            {
                "selected_date": "2026-12-10",
            },
        )

        self.assertRedirects(
            response,
            f"{self.results_url}?selected_date=2026-12-10",
            fetch_redirect_response=False,
        )
        booking = CustomerBooking.objects.get(customer=self.customer)
        self.assertEqual(booking.selected_date.isoformat(), "2026-12-10")

    def test_results_page_shows_one_album_per_available_active_vendor(self):
        response = self.client.get(
            self.results_url,
            {
                "selected_date": "2026-12-10",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Showing matches for 10 Dec 2026.")
        matched_venues = response.context["matched_venues"]
        self.assertEqual(len(matched_venues), 1)
        self.assertEqual(matched_venues[0]["vendor_id"], self.available_vendor.pk)
        self.assertEqual(matched_venues[0]["photo_count"], 2)
        self.assertEqual(
            matched_venues[0]["cover_photo_url"],
            "/media/vendor_photos/available.jpg",
        )
        self.assertContains(
            response,
            reverse("customer_vendor_gallery", args=[self.available_vendor.pk]),
        )
        self.assertNotContains(response, "/media/vendor_photos/available-2.jpg")

    def test_gallery_page_shows_all_images_for_selected_vendor_only(self):
        response = self.client.get(
            reverse("customer_vendor_gallery", args=[self.available_vendor.pk]),
            {
                "selected_date": "2026-12-10",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/media/vendor_photos/available.jpg")
        self.assertContains(response, "/media/vendor_photos/available-2.jpg")
        self.assertContains(response, 'data-gallery-close')
        self.assertContains(response, 'event.key === "Escape"')
        self.assertNotContains(response, "Vendor ID")
        self.assertNotContains(response, "/media/vendor_photos/unavailable.jpg")

    def test_results_page_shows_empty_state_when_no_matches_exist(self):
        response = self.client.get(
            self.results_url,
            {
                "selected_date": "2026-12-11",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No venues are available for this date yet")
        self.assertEqual(response.context["matched_venues"], [])


class WeddingPlanFlowTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            name="Asha",
            email="asha@example.com",
            phone="9999999999",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        self.customer_page_url = reverse("customer_page")
        self.success_url = reverse("customer_plan_success")
        self.available_vendor = Vendor.objects.create(
            business_name="Rose Events",
            owner_name="Maya Patel",
            email="vendor@example.com",
            phone="9988776655",
            subscription_id="SUB-101",
            password_hash=hashlib.sha256("vendorpass123".encode()).hexdigest(),
            status="active",
        )
        VendorAvailability.objects.create(
            vendor=self.available_vendor,
            available_date="2026-12-10",
        )
        VendorPhoto.objects.create(
            vendor=self.available_vendor,
            image="vendor_photos/available.jpg",
        )

    def _planner_payload(self):
        return {
            "wedding_date": "2026-12-10",
            "selected_wedding_dates": "2026-12-10,2026-12-12,2026-12-14",
            "location": "Hyderabad",
            "wedding_type": "destination",
            "number_of_guests": "200",
            "number_of_event_days": "3",
            "wedding_events": ["engagement", "wedding_ceremony"],
            "venue_requirements": ["indoor", "custom"],
            "custom_venue": "Lakeview Convention Center",
            "special_requirements": "Need wheelchair access and floral stage setup.",
            "room_requirements": "11_25",
            "food_preference": "both",
            "cuisine_preferences": ["south_indian", "continental"],
            "service_type": "buffet",
            "vendor_requirements": ["decorator", "photography"],
            "style_themes": ["royal", "garden"],
        }

    def test_logged_in_customer_can_save_wedding_plan(self):
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

        response = self.client.post(self.customer_page_url, self._planner_payload())

        self.assertRedirects(response, self.success_url, fetch_redirect_response=False)
        plan = WeddingPlan.objects.get(customer=self.customer)
        self.assertEqual(plan.location, "Hyderabad")
        self.assertEqual(plan.service_type, "buffet")
        self.assertEqual(plan.wedding_events, "engagement,wedding_ceremony")
        self.assertEqual(plan.wedding_date.isoformat(), "2026-12-10")
        self.assertEqual(plan.selected_wedding_dates, "2026-12-10,2026-12-12,2026-12-14")

    def test_customer_save_preserves_tab_context_and_redirects_to_success_page(self):
        customer_tab_id = "customer-tab"
        session = self.client.session
        session["account_role"] = "vendor"
        session["account_id"] = self.available_vendor.pk
        session["account_email"] = self.available_vendor.email
        session["display_name"] = self.available_vendor.owner_name
        session["tab_auth_contexts"] = {
            customer_tab_id: {
                "role": "customer",
                "display_name": self.customer.name,
                "account_id": self.customer.pk,
                "account_email": self.customer.email,
                "customer_plan_locked": False,
            }
        }
        session.save()

        payload = self._planner_payload()
        payload["tab_id"] = customer_tab_id

        response = self.client.post(self.customer_page_url, payload)
        success_response = self.client.get(f"{self.success_url}?tab_id={customer_tab_id}")

        self.assertRedirects(
            response,
            f"{self.success_url}?tab_id={customer_tab_id}",
            fetch_redirect_response=False,
        )
        self.assertEqual(success_response.status_code, 200)
        self.assertContains(success_response, "Your wedding plan has been saved successfully.")
        self.assertNotContains(success_response, "Vendor Dashboard")

    def test_wedding_plan_requires_date_from_custom_calendar(self):
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

        payload = self._planner_payload()
        payload["wedding_date"] = ""
        payload["selected_wedding_dates"] = ""

        response = self.client.post(self.customer_page_url, payload)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please select at least one wedding date from the Indian calendar.")
        self.assertFalse(WeddingPlan.objects.filter(customer=self.customer).exists())

    def test_logged_in_customer_can_save_multiple_wedding_dates(self):
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

        payload = self._planner_payload()
        payload["selected_wedding_dates"] = "2026-12-14,2026-12-10,2026-12-12"
        payload["wedding_date"] = ""

        response = self.client.post(self.customer_page_url, payload)

        self.assertRedirects(response, self.success_url, fetch_redirect_response=False)
        plan = WeddingPlan.objects.get(customer=self.customer)
        self.assertEqual(plan.wedding_date.isoformat(), "2026-12-10")
        self.assertEqual(plan.selected_wedding_dates, "2026-12-10,2026-12-12,2026-12-14")

    def test_customer_stays_on_success_page_after_submission(self):
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

        submit_response = self.client.post(self.customer_page_url, self._planner_payload())
        self.assertRedirects(submit_response, self.success_url, fetch_redirect_response=False)

        page_response = self.client.get(self.customer_page_url)
        self.assertRedirects(page_response, self.success_url, fetch_redirect_response=False)

    def test_customer_login_redirects_to_success_page_when_plan_exists(self):
        WeddingPlan.objects.create(
            customer=self.customer,
            wedding_date="2026-12-10",
            location="Hyderabad",
            wedding_type="destination",
            number_of_guests="200",
            number_of_event_days="3",
            wedding_events="engagement,wedding_ceremony",
            venue_requirements="indoor,custom",
            custom_venue="Lakeview Convention Center",
            special_requirements="Need wheelchair access and floral stage setup.",
            room_requirements="11_25",
            food_preference="both",
            cuisine_preferences="south_indian,continental",
            service_type="buffet",
            vendor_requirements="decorator,photography",
            style_themes="royal,garden",
        )

        response = self.client.post(
            reverse("login"),
            {
                "identifier": self.customer.email,
                "password": "secret123",
            },
        )

        self.assertRedirects(response, self.success_url, fetch_redirect_response=False)

    def test_customer_returns_to_success_page_after_logout_and_login(self):
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

        submit_response = self.client.post(self.customer_page_url, self._planner_payload())
        self.assertRedirects(submit_response, self.success_url, fetch_redirect_response=False)

        logout_response = self.client.post(reverse("logout"))
        self.assertRedirects(logout_response, reverse("login"), fetch_redirect_response=False)

        login_response = self.client.post(
            reverse("login"),
            {
                "identifier": self.customer.email,
                "password": "secret123",
            },
        )
        self.assertRedirects(login_response, self.success_url, fetch_redirect_response=False)

        customer_page_response = self.client.get(self.customer_page_url)
        self.assertRedirects(customer_page_response, self.success_url, fetch_redirect_response=False)

    def test_success_page_shows_available_vendor_photos_without_matchmaking_section(self):
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

        submit_response = self.client.post(self.customer_page_url, self._planner_payload())
        self.assertRedirects(submit_response, self.success_url, fetch_redirect_response=False)

        response = self.client.get(self.success_url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Venue Matchmaking")
        self.assertNotContains(response, "Find vendors available on your selected date.")
        self.assertContains(response, "Available Venue Photos")
        self.assertContains(response, "/media/vendor_photos/available.jpg")

    def test_customer_plan_save_recovers_when_account_id_missing(self):
        session = self.client.session
        session["account_role"] = "customer"
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

        response = self.client.post(self.customer_page_url, self._planner_payload())

        self.assertRedirects(response, self.success_url, fetch_redirect_response=False)
        self.assertTrue(WeddingPlan.objects.filter(customer=self.customer).exists())

        refreshed_session = self.client.session
        self.assertEqual(str(refreshed_session.get("account_id")), str(self.customer.pk))

    def test_superuser_preview_cannot_save_wedding_plan(self):
        superuser = User.objects.create_superuser(
            username="superadmin",
            email="superadmin@example.com",
            password="superpass123",
        )
        self.client.force_login(superuser)

        response = self.client.post(self.customer_page_url, self._planner_payload())

        expected_redirect = f"{reverse('access_denied')}?{urlencode({'next': reverse('customer_page')})}"
        self.assertRedirects(response, expected_redirect, fetch_redirect_response=False)
        self.assertFalse(WeddingPlan.objects.filter(customer=self.customer).exists())


class CustomerCountdownTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            name="Meera",
            email="meera@example.com",
            phone="9999999988",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        self.success_url = reverse("customer_plan_success")
        self.countdown_url = reverse("customer_countdown")

        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

    def _create_plan(self, wedding_date):
        return WeddingPlan.objects.create(
            customer=self.customer,
            wedding_date=wedding_date,
            location="Jaipur",
            food_preference="both",
        )

    def test_success_page_renders_countdown_widget_with_live_context(self):
        future_days = 12
        self._create_plan(date.today() + timedelta(days=future_days))

        response = self.client.get(self.success_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Days to Go")
        self.assertContains(response, self.countdown_url)
        self.assertEqual(response.context["countdown_days_remaining"], future_days)
        self.assertTrue(response.context["countdown_has_target_date"])

    def test_countdown_page_clamps_past_wedding_dates_to_zero(self):
        self._create_plan(date.today() - timedelta(days=4))

        response = self.client.get(self.countdown_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Hours")
        self.assertContains(response, "Minutes")
        self.assertContains(response, "Seconds")
        self.assertEqual(response.context["countdown_days_remaining"], 0)
        self.assertTrue(response.context["countdown_has_target_date"])

    def test_countdown_page_shows_placeholder_when_no_plan_exists(self):
        response = self.client.get(self.countdown_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Venue date not selected")
        self.assertFalse(response.context["countdown_has_target_date"])
        self.assertIsNone(response.context["countdown_days_remaining"])


class GoogleHolidayCalendarTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            name="Priya",
            email="priya@example.com",
            phone="9999999998",
            password_hash=hashlib.sha256("secret123".encode()).hexdigest(),
            status="active",
        )
        session = self.client.session
        session["account_role"] = "customer"
        session["account_id"] = self.customer.pk
        session["account_email"] = self.customer.email
        session["display_name"] = self.customer.name
        session.save()

    def test_parse_google_ics_events_extracts_holiday_fields(self):
        sample_ics = """BEGIN:VCALENDAR
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261020
DTEND;VALUE=DATE:20261021
UID:test-dussehra
DESCRIPTION:Public holiday
SUMMARY:Dussehra
END:VEVENT
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261108
DTEND;VALUE=DATE:20261109
UID:test-diwali
DESCRIPTION:Public holiday
SUMMARY:Diwali/Deepavali
END:VEVENT
END:VCALENDAR
"""

        events = parse_google_ics_events(sample_ics)

        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["title"], "Dussehra")
        self.assertEqual(events[0]["start_date"].isoformat(), "2026-10-20")
        self.assertEqual(events[0]["source_type"], "Public holiday")
        self.assertEqual(events[1]["category"], "Festival of Lights")

    @patch("accounts.views.get_google_india_holidays_month")
    def test_customer_festival_endpoint_returns_month_payload(self, mock_get_google_india_holidays_month):
        mock_get_google_india_holidays_month.return_value = {
            "year": 2026,
            "month": 11,
            "month_label": "November 2026",
            "festivals": [
                {
                    "id": "diwali-2026",
                    "title": "Diwali/Deepavali",
                    "start_date": "2026-11-08",
                    "end_date": "2026-11-08",
                    "dates_in_month": ["2026-11-08"],
                    "display_date": "08 Nov 2026",
                    "display_range": "08 Nov 2026",
                    "source_type": "Public holiday",
                    "category": "Festival of Lights",
                    "detail": "Diwali is a major Hindu festival marked by lamps and family gatherings.",
                },
            ],
            "source": {
                "name": "Google Calendar - Holidays in India",
                "url": "https://calendar.google.com/example.ics",
            },
        }

        response = self.client.get(
            reverse("customer_festival_calendar"),
            {
                "year": 2026,
                "month": 11,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["month_label"], "November 2026")
        self.assertEqual(response.json()["festivals"][0]["title"], "Diwali/Deepavali")

    def test_customer_page_renders_google_holiday_calendar_panel(self):
        response = self.client.get(reverse("customer_page"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "India Public Holiday Calendar")
        self.assertContains(response, "data-wedding-dates-input", html=False)
        self.assertContains(response, reverse("customer_festival_calendar"))
        self.assertContains(response, "data-wedding-date-input", html=False)
        self.assertContains(response, "Choose one or more wedding dates from the custom calendar below")
