from django.contrib import admin

from .models import (
    CustomerStory,
    GiftingProduct,
    GiftingProductImage,
    SupportAdminNotification,
    SupportConversation,
    SupportConversationParticipant,
    SupportMessage,
    SupportMessageAttachment,
    WeddingPlan,
)


@admin.register(CustomerStory)
class CustomerStoryAdmin(admin.ModelAdmin):
    list_display = ("title", "customer_name", "category", "created_at")
    search_fields = ("title", "customer_name", "description")
    list_filter = ("category", "created_at")


@admin.register(WeddingPlan)
class WeddingPlanAdmin(admin.ModelAdmin):
    list_display = (
        "customer",
        "wedding_date",
        "location",
        "wedding_type",
        "number_of_guests",
        "food_preference",
        "service_type",
        "updated_at",
    )
    search_fields = ("customer__name", "customer__email")
    list_filter = ("wedding_type", "food_preference", "service_type", "wedding_date")


class GiftingProductImageInline(admin.TabularInline):
    model = GiftingProductImage
    extra = 1


@admin.register(GiftingProduct)
class GiftingProductAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "minimum_order_quantity", "is_active", "updated_at")
    search_fields = ("name",)
    list_filter = ("is_active", "updated_at")
    inlines = [GiftingProductImageInline]


class SupportConversationParticipantInline(admin.TabularInline):
    model = SupportConversationParticipant
    extra = 0
    readonly_fields = ("role", "customer", "vendor", "admin_user", "joined_at", "last_seen_at")
    can_delete = False


class SupportMessageInline(admin.TabularInline):
    model = SupportMessage
    extra = 0
    fields = (
        "sender_role",
        "sender_customer",
        "sender_vendor",
        "sender_admin",
        "recipient_role",
        "recipient_customer",
        "recipient_vendor",
        "recipient_admin",
        "body",
        "is_read",
        "read_at",
        "created_at",
    )
    readonly_fields = fields
    can_delete = False


class SupportMessageAttachmentInline(admin.TabularInline):
    model = SupportMessageAttachment
    extra = 0
    fields = ("original_name", "content_type", "size", "uploaded_at")
    readonly_fields = fields
    can_delete = False


@admin.register(SupportConversation)
class SupportConversationAdmin(admin.ModelAdmin):
    list_display = ("customer", "vendor", "assigned_admin", "is_open", "last_message_at", "created_at")
    search_fields = (
        "customer__name",
        "customer__email",
        "vendor__business_name",
        "vendor__owner_name",
        "vendor__email",
        "assigned_admin__username",
    )
    list_filter = ("is_open", "last_message_at", "created_at")
    inlines = [SupportConversationParticipantInline, SupportMessageInline]


@admin.register(SupportMessage)
class SupportMessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "sender_role", "recipient_role", "created_at", "is_read")
    search_fields = (
        "body",
        "conversation__customer__name",
        "conversation__customer__email",
        "conversation__vendor__business_name",
        "conversation__vendor__owner_name",
        "conversation__vendor__email",
    )
    list_filter = ("sender_role", "recipient_role", "is_read", "created_at")
    inlines = [SupportMessageAttachmentInline]


@admin.register(SupportAdminNotification)
class SupportAdminNotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "recipient_admin", "conversation", "is_read", "created_at")
    search_fields = (
        "title",
        "body",
        "conversation__customer__name",
        "conversation__vendor__business_name",
        "recipient_admin__username",
    )
    list_filter = ("is_read", "created_at")
    readonly_fields = ("recipient_admin", "conversation", "message", "title", "body", "created_at")
