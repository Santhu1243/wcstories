from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import get_valid_filename
import random
import string
import uuid


STORY_CATEGORY_CHOICES = [
    ("budget", "Budget Weddings"),
    ("luxury", "Luxury Weddings"),
    ("destination", "Destination Weddings"),
    ("traditional", "Traditional Weddings"),
]

VENUE_TYPE_CHOICES = [
    ("banquet", "Banquet Hall"),
    ("beach", "Beach Venue"),
    ("garden", "Garden Venue"),
    ("hotel", "Hotel Ballroom"),
    ("palace", "Palace / Heritage Venue"),
    ("resort", "Resort"),
]

FOOD_PREFERENCE_CHOICES = [
    ("veg", "Veg"),
    ("non-veg", "Non-Veg"),
    ("both", "Both"),
]

WEDDING_TYPE_CHOICES = [
    ("destination", "Destination Wedding"),
    ("local", "Local Wedding"),
]

GUEST_COUNT_CHOICES = [
    ("50", "Up to 50"),
    ("100", "51 - 100"),
    ("200", "101 - 200"),
    ("300", "201 - 300"),
    ("500", "301 - 500"),
    ("500_plus", "500+"),
]

EVENT_DAY_CHOICES = [
    ("1", "1 Day"),
    ("2", "2 Days"),
    ("3", "3 Days"),
    ("4", "4 Days"),
    ("5", "5 Days"),
]

WEDDING_EVENT_CHOICES = [
    ("engagement", "Engagement"),
    ("mehendi", "Mehendi"),
    ("haldi", "Haldi"),
    ("wedding_ceremony", "Wedding Ceremony"),
    ("reception", "Reception"),
]

VENUE_REQUIREMENT_CHOICES = [
    ("indoor", "Indoor"),
    ("outdoor", "Outdoor"),
    ("banquet_hall", "Banquet Hall"),
    ("farmhouse", "Farmhouse"),
    ("temple_hall", "Temple Wedding Hall"),
    ("custom", "Custom Venue"),
]

ROOM_REQUIREMENT_CHOICES = [
    ("none", "No Rooms Needed"),
    ("1_10", "1 - 10 Rooms"),
    ("11_25", "11 - 25 Rooms"),
    ("26_50", "26 - 50 Rooms"),
    ("50_plus", "50+ Rooms"),
]

CUISINE_PREFERENCE_CHOICES = [
    ("south_indian", "South Indian"),
    ("north_indian", "North Indian"),
    ("chinese", "Chinese"),
    ("continental", "Continental"),
]

SERVICE_TYPE_CHOICES = [
    ("live_counters", "Live Counters"),
    ("buffet", "Buffet"),
]

VENDOR_REQUIREMENT_CHOICES = [
    ("decorator", "Wedding Decorator"),
    ("photography", "Photographer/Videographer"),
    ("planner", "Wedding Planner"),
    ("dj_band", "DJ / Music Band"),
    ("tent_house", "Tent House"),
]

STYLE_THEME_CHOICES = [
    ("traditional", "Traditional"),
    ("royal", "Royal"),
    ("vintage", "Vintage"),
    ("beach", "Beach"),
    ("garden", "Garden"),
    ("religious", "Religious Ceremony"),
]

ACCESS_STATUS_CHOICES = [
    ("pending", "Pending Approval"),
    ("active", "Active"),
    ("disabled", "Disabled"),
    ("restricted", "Restricted"),
]

SUPPORT_ROLE_CHOICES = [
    ("customer", "Customer"),
    ("vendor", "Vendor"),
    ("superadmin", "Superadmin"),
]


def support_attachment_upload_path(instance, filename):
    safe_name = get_valid_filename(filename or "attachment")
    extension = ""
    if "." in safe_name:
        extension = f".{safe_name.rsplit('.', 1)[-1].lower()}"
    conversation_id = instance.message.conversation_id if instance.message_id else "pending"
    return f"support_attachments/{conversation_id}/{uuid.uuid4().hex}{extension}"


def _fallback_label(value):
    return value.replace("_", " ").replace("-", " ").title()


def _get_choice_label(value, choices):
    return dict(choices).get(value, _fallback_label(value))


def _get_choice_labels(raw_value, choices):
    if not raw_value:
        return ""
    return ", ".join(_get_choice_label(item, choices) for item in raw_value.split(",") if item)


def generate_unique_license_number(model_class, prefix):
    while True:
        suffix = "".join(random.choices(string.digits, k=8))
        license_number = f"{prefix}{suffix}"
        if not model_class.objects.filter(license_number=license_number).exists():
            return license_number


# ================================
# VENDOR MODEL
# ================================

class Vendor(models.Model):
    business_name = models.CharField(max_length=200)
    owner_name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    password_hash = models.CharField(max_length=255)
    license_number = models.CharField(max_length=20, unique=True, editable=False)
    subscription_id = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=50,
        choices=ACCESS_STATUS_CHOICES,
        default="pending",
    )

    def save(self, *args, **kwargs):
        if not self.license_number:
            self.license_number = generate_unique_license_number(Vendor, "VEN")
        super().save(*args, **kwargs)

    def __str__(self):
        return self.business_name


class VendorPhoto(models.Model):
    vendor = models.ForeignKey(
        Vendor,
        on_delete=models.CASCADE,
        related_name="photos",
    )
    image = models.FileField(upload_to="vendor_photos/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.vendor.business_name} photo {self.pk}"


class VendorCalendarEvent(models.Model):
    vendor = models.ForeignKey(
        Vendor,
        on_delete=models.CASCADE,
        related_name="calendar_events",
    )
    event_date = models.DateField()
    title = models.CharField(max_length=160)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["event_date", "title", "-updated_at"]

    def __str__(self):
        return f"{self.vendor.business_name} - {self.title} ({self.event_date.isoformat()})"


class VendorAvailability(models.Model):
    vendor = models.ForeignKey(
        Vendor,
        on_delete=models.CASCADE,
        related_name="availability_dates",
    )
    available_date = models.DateField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["available_date", "vendor_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["vendor", "available_date"],
                name="unique_vendor_availability_date",
            ),
        ]
        indexes = [
            models.Index(fields=["available_date", "vendor"], name="vendor_avail_lookup_idx"),
        ]

    def __str__(self):
        return f"{self.vendor.business_name} available on {self.available_date.isoformat()}"


# ================================
# CUSTOMER MODEL
# ================================

class Customer(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    password_hash = models.CharField(max_length=255)
    license_number = models.CharField(max_length=20, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=50,
        choices=ACCESS_STATUS_CHOICES,
        default="pending",
    )

    def save(self, *args, **kwargs):
        if not self.license_number:
            self.license_number = generate_unique_license_number(Customer, "CUS")
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class CustomerBooking(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="booking_searches",
    )
    selected_date = models.DateField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["selected_date", "customer"], name="customer_booking_lookup_idx"),
        ]

    def __str__(self):
        return f"{self.customer.name} booking search for {self.selected_date.isoformat()}"


class CustomerStory(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    image = models.FileField(upload_to="customer_stories/", blank=True, null=True)
    customer_name = models.CharField(max_length=200, blank=True)
    category = models.CharField(
        max_length=30,
        choices=STORY_CATEGORY_CHOICES,
        default="luxury",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class WeddingPlan(models.Model):
    customer = models.OneToOneField(
        Customer,
        on_delete=models.CASCADE,
        related_name="wedding_plan",
    )
    wedding_date = models.DateField()
    selected_wedding_dates = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    wedding_type = models.CharField(max_length=20, choices=WEDDING_TYPE_CHOICES, blank=True)
    number_of_guests = models.CharField(max_length=20, choices=GUEST_COUNT_CHOICES, blank=True)
    number_of_event_days = models.CharField(max_length=10, choices=EVENT_DAY_CHOICES, blank=True)
    wedding_events = models.TextField(blank=True)
    venue_requirements = models.TextField(blank=True)
    custom_venue = models.CharField(max_length=200, blank=True)
    special_requirements = models.TextField(blank=True)
    room_requirements = models.CharField(max_length=20, choices=ROOM_REQUIREMENT_CHOICES, blank=True)
    budget = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    venue_type = models.CharField(max_length=30, choices=VENUE_TYPE_CHOICES, blank=True)
    food_preference = models.CharField(max_length=20, choices=FOOD_PREFERENCE_CHOICES)
    cuisine_preferences = models.TextField(blank=True)
    service_type = models.CharField(max_length=30, choices=SERVICE_TYPE_CHOICES, blank=True)
    vendor_requirements = models.TextField(blank=True)
    style_themes = models.TextField(blank=True)
    venue_capacity = models.PositiveIntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.customer.name} Wedding Plan"

    @property
    def wedding_events_display_text(self):
        return _get_choice_labels(self.wedding_events, WEDDING_EVENT_CHOICES)

    @property
    def selected_wedding_dates_list(self):
        if not self.selected_wedding_dates:
            return [self.wedding_date.isoformat()] if self.wedding_date else []

        return [item for item in self.selected_wedding_dates.split(",") if item]

    @property
    def selected_wedding_dates_display_text(self):
        if not self.selected_wedding_dates_list:
            return ""

        formatted_dates = []
        for raw_value in self.selected_wedding_dates_list:
            try:
                formatted_dates.append(models.DateField().to_python(raw_value).strftime("%b %d, %Y"))
            except (TypeError, ValueError, AttributeError):
                formatted_dates.append(raw_value)
        return ", ".join(formatted_dates)

    @property
    def venue_requirements_display_text(self):
        return _get_choice_labels(self.venue_requirements, VENUE_REQUIREMENT_CHOICES)

    @property
    def cuisine_preferences_display_text(self):
        return _get_choice_labels(self.cuisine_preferences, CUISINE_PREFERENCE_CHOICES)

    @property
    def vendor_requirements_display_text(self):
        return _get_choice_labels(self.vendor_requirements, VENDOR_REQUIREMENT_CHOICES)

    @property
    def style_themes_display_text(self):
        return _get_choice_labels(self.style_themes, STYLE_THEME_CHOICES)


class GiftingProduct(models.Model):
    name = models.CharField(max_length=180)
    image = models.FileField(upload_to="gifting_products/", blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_order_quantity = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "-updated_at"]

    def __str__(self):
        return self.name

    def _gallery_images(self):
        prefetched = getattr(self, "_prefetched_objects_cache", {})
        if "catalog_images" in prefetched:
            return list(prefetched["catalog_images"])
        return list(self.catalog_images.all())

    @property
    def customization_preview_image(self):
        images = self._gallery_images()
        selected_image = next((image for image in images if image.is_customization_preview), None)
        return selected_image or (images[0] if images else None)

    @property
    def display_image(self):
        return self.customization_preview_image or (self.image if self.image else None)

    @property
    def display_image_url(self):
        display_image = self.display_image
        if not display_image:
            return ""
        if hasattr(display_image, "image"):
            return display_image.image.url
        return display_image.url


class GiftingProductImage(models.Model):
    product = models.ForeignKey(
        GiftingProduct,
        on_delete=models.CASCADE,
        related_name="catalog_images",
    )
    image = models.FileField(upload_to="gifting_products/")
    alt_text = models.CharField(max_length=180, blank=True)
    is_customization_preview = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["product"],
                condition=models.Q(is_customization_preview=True),
                name="unique_gifting_product_preview_image",
            ),
        ]

    def __str__(self):
        return f"{self.product.name} image {self.pk}"


class GiftingCustomization(models.Model):
    TEXT_ORIENTATION_CHOICES = [
        ("vertical", "Vertical"),
        ("horizontal", "Horizontal"),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="gifting_customizations",
    )
    product = models.ForeignKey(
        GiftingProduct,
        on_delete=models.CASCADE,
        related_name="customizations",
    )
    logo_image = models.FileField(upload_to="gifting_logos/", blank=True, null=True)
    custom_text = models.CharField(max_length=120, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    logo_x = models.PositiveSmallIntegerField(default=50)
    logo_y = models.PositiveSmallIntegerField(default=42)
    logo_size = models.PositiveSmallIntegerField(default=28)
    text_x = models.PositiveSmallIntegerField(default=70)
    text_y = models.PositiveSmallIntegerField(default=58)
    text_size = models.PositiveSmallIntegerField(default=22)
    text_orientation = models.CharField(
        max_length=20,
        choices=TEXT_ORIENTATION_CHOICES,
        default="vertical",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.customer.name} - {self.product.name}"


class SupportConversation(models.Model):
    customer = models.OneToOneField(
        Customer,
        on_delete=models.CASCADE,
        related_name="support_conversation",
        blank=True,
        null=True,
    )
    vendor = models.OneToOneField(
        Vendor,
        on_delete=models.CASCADE,
        related_name="support_conversation",
        blank=True,
        null=True,
    )
    assigned_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="assigned_support_conversations",
        blank=True,
        null=True,
    )
    subject = models.CharField(max_length=160, default="Wedding Cloud Support")
    is_open = models.BooleanField(default=True)
    last_message_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_message_at", "-updated_at"]
        indexes = [
            models.Index(fields=["last_message_at", "customer"], name="support_conversation_sort_idx"),
            models.Index(fields=["last_message_at", "vendor"], name="support_vendor_conv_sort_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(customer__isnull=False, vendor__isnull=True)
                    | models.Q(customer__isnull=True, vendor__isnull=False)
                ),
                name="support_conversation_single_actor",
            ),
        ]

    def __str__(self):
        if self.customer_id:
            return f"Support conversation for {self.customer.name}"
        if self.vendor_id:
            return f"Support conversation for {self.vendor.business_name}"
        return f"Support conversation {self.pk}"


class SupportConversationParticipant(models.Model):
    conversation = models.ForeignKey(
        SupportConversation,
        on_delete=models.CASCADE,
        related_name="participants",
    )
    role = models.CharField(max_length=20, choices=SUPPORT_ROLE_CHOICES)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="support_participations",
        blank=True,
        null=True,
    )
    vendor = models.ForeignKey(
        Vendor,
        on_delete=models.CASCADE,
        related_name="support_participations",
        blank=True,
        null=True,
    )
    admin_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="support_participations",
        blank=True,
        null=True,
    )
    joined_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["role", "joined_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["conversation", "customer"],
                condition=models.Q(customer__isnull=False),
                name="unique_support_customer_participant",
            ),
            models.UniqueConstraint(
                fields=["conversation", "vendor"],
                condition=models.Q(vendor__isnull=False),
                name="unique_support_vendor_participant",
            ),
            models.UniqueConstraint(
                fields=["conversation", "admin_user"],
                condition=models.Q(admin_user__isnull=False),
                name="unique_support_admin_participant",
            ),
        ]

    def __str__(self):
        if self.role == "customer" and self.customer:
            return f"{self.customer.name} in conversation {self.conversation_id}"
        if self.role == "vendor" and self.vendor:
            return f"{self.vendor.business_name} in conversation {self.conversation_id}"
        if self.admin_user:
            return f"{self.admin_user.username} in conversation {self.conversation_id}"
        return f"{self.role} participant {self.pk}"


class SupportMessage(models.Model):
    conversation = models.ForeignKey(
        SupportConversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender_role = models.CharField(max_length=20, choices=SUPPORT_ROLE_CHOICES)
    sender_customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        related_name="support_messages_sent",
        blank=True,
        null=True,
    )
    sender_vendor = models.ForeignKey(
        Vendor,
        on_delete=models.SET_NULL,
        related_name="support_messages_sent",
        blank=True,
        null=True,
    )
    sender_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="support_messages_sent",
        blank=True,
        null=True,
    )
    recipient_role = models.CharField(max_length=20, choices=SUPPORT_ROLE_CHOICES)
    recipient_customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        related_name="support_messages_received",
        blank=True,
        null=True,
    )
    recipient_vendor = models.ForeignKey(
        Vendor,
        on_delete=models.SET_NULL,
        related_name="support_messages_received",
        blank=True,
        null=True,
    )
    recipient_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="support_messages_received",
        blank=True,
        null=True,
    )
    body = models.TextField(max_length=2000, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [
            models.Index(fields=["conversation", "created_at"], name="support_message_timeline_idx"),
            models.Index(
                fields=["conversation", "recipient_role", "is_read"],
                name="support_message_unread_idx",
            ),
        ]

    def __str__(self):
        return f"Message {self.pk} in conversation {self.conversation_id}"


class SupportMessageAttachment(models.Model):
    message = models.ForeignKey(
        SupportMessage,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    file = models.FileField(upload_to=support_attachment_upload_path)
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=120, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["uploaded_at", "pk"]
        indexes = [
            models.Index(fields=["message", "uploaded_at"], name="support_attach_timeline_idx"),
        ]

    def __str__(self):
        return self.original_name or f"Attachment {self.pk}"


class SupportAdminNotification(models.Model):
    recipient_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="support_notifications",
    )
    conversation = models.ForeignKey(
        SupportConversation,
        on_delete=models.CASCADE,
        related_name="admin_notifications",
    )
    message = models.ForeignKey(
        SupportMessage,
        on_delete=models.CASCADE,
        related_name="admin_notifications",
    )
    title = models.CharField(max_length=160)
    body = models.CharField(max_length=240, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient_admin", "message"],
                name="unique_support_notification_per_admin_message",
            ),
        ]
        indexes = [
            models.Index(
                fields=["recipient_admin", "is_read", "created_at"],
                name="support_notify_unread_idx",
            ),
            models.Index(
                fields=["recipient_admin", "conversation", "is_read"],
                name="support_notify_thread_idx",
            ),
        ]

    def __str__(self):
        return self.title
