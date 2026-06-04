from django import forms
from django.contrib.auth.password_validation import validate_password

from .models import Customer, CustomerStory, GiftingCustomization, GiftingProduct, GiftingProductImage, Vendor
from .security import hash_account_password


MAX_IMAGE_UPLOAD_SIZE = 5 * 1024 * 1024
ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def _validate_uploaded_image(uploaded_file):
    if not uploaded_file:
        return

    content_type = getattr(uploaded_file, "content_type", "")
    if content_type and content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise forms.ValidationError("Upload a JPG, PNG, WEBP, or GIF image.")

    if uploaded_file.size > MAX_IMAGE_UPLOAD_SIZE:
        raise forms.ValidationError("Image uploads must be 5MB or smaller.")


class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.FileField):
    widget = MultipleImageInput

    def clean(self, data, initial=None):
        files = data or []
        if not isinstance(files, (list, tuple)):
            files = [files]

        cleaned_files = []
        errors = []
        for uploaded_file in files:
            if not uploaded_file:
                continue
            try:
                _validate_uploaded_image(uploaded_file)
            except forms.ValidationError as exc:
                errors.extend(exc.messages)
            else:
                cleaned_files.append(uploaded_file)

        if errors:
            raise forms.ValidationError(errors)
        if self.required and not cleaned_files:
            raise forms.ValidationError(self.error_messages["required"], code="required")
        return cleaned_files


class _DashboardModelForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "autocomplete": "new-password",
                "placeholder": "Enter a password",
            }
        ),
        help_text="Leave blank while editing to keep the current password.",
    )

    def __init__(self, *args, require_password=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.require_password = require_password

        for field_name, field in self.fields.items():
            if field_name == "password":
                continue
            css_class = "form-control"
            field.widget.attrs.setdefault("class", css_class)

    def clean_password(self):
        password = self.cleaned_data.get("password", "")
        if self.require_password and not password:
            raise forms.ValidationError("Password is required.")
        if password:
            validate_password(password)
        return password

    def _set_password_hash(self, instance):
        password = self.cleaned_data.get("password")
        if password:
            instance.password_hash = hash_account_password(password)


class CustomerDashboardForm(_DashboardModelForm):
    class Meta:
        model = Customer
        fields = ("name", "email", "phone", "status")

    def save(self, commit=True):
        customer = super().save(commit=False)
        self._set_password_hash(customer)
        if commit:
            customer.save()
        return customer


class VendorDashboardForm(_DashboardModelForm):
    class Meta:
        model = Vendor
        fields = ("business_name", "owner_name", "email", "phone", "subscription_id", "status")

    def save(self, commit=True):
        vendor = super().save(commit=False)
        self._set_password_hash(vendor)
        if commit:
            vendor.save()
        return vendor


class CustomerStoryForm(forms.ModelForm):
    class Meta:
        model = CustomerStory
        fields = ("title", "description", "image", "customer_name", "category")
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Story title"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 5, "placeholder": "Write the story shown on the landing page"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "customer_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Couple or customer name"}),
            "category": forms.Select(attrs={"class": "form-control"}),
        }

    def clean_image(self):
        image = self.cleaned_data.get("image")
        _validate_uploaded_image(image)
        return image


class GiftingProductForm(forms.ModelForm):
    images = MultipleImageField(
        required=False,
        widget=MultipleImageInput(
            attrs={
                "class": "form-control",
                "accept": "image/*",
                "multiple": "multiple",
                "data-product-image-upload": "",
            }
        ),
    )
    existing_preview_image = forms.IntegerField(required=False)
    new_preview_index = forms.IntegerField(
        required=False,
        min_value=0,
        widget=forms.HiddenInput(attrs={"data-product-new-preview-index": ""}),
    )

    class Meta:
        model = GiftingProduct
        fields = ("name", "price", "minimum_order_quantity", "is_active")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Gift product name"}),
            "price": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
            "minimum_order_quantity": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
            "is_active": forms.CheckboxInput(attrs={"class": "dashboard-checkbox"}),
        }

    def _delete_image_ids(self):
        field_name = self.add_prefix("delete_image_ids")
        raw_values = self.data.getlist(field_name) if hasattr(self.data, "getlist") else []
        image_ids = []
        for raw_value in raw_values:
            try:
                image_ids.append(int(raw_value))
            except (TypeError, ValueError):
                continue
        return image_ids

    def clean(self):
        cleaned_data = super().clean()
        uploaded_images = cleaned_data.get("images") or []
        delete_image_ids = set(self._delete_image_ids())
        existing_images = []
        if self.instance and self.instance.pk:
            existing_images = list(self.instance.catalog_images.all())

        remaining_existing_count = len([image for image in existing_images if image.pk not in delete_image_ids])
        has_legacy_image = bool(getattr(self.instance, "image", None)) and not existing_images
        if not uploaded_images and remaining_existing_count == 0 and not has_legacy_image:
            self.add_error("images", "Upload at least one product image.")
        return cleaned_data

    def clean_minimum_order_quantity(self):
        minimum_order_quantity = self.cleaned_data.get("minimum_order_quantity")
        if minimum_order_quantity is None or minimum_order_quantity < 1:
            raise forms.ValidationError("Minimum order quantity must be at least 1.")
        return minimum_order_quantity

    def save(self, commit=True):
        product = super().save(commit=False)
        if commit:
            product.save()
            self.save_m2m()
            self._save_gallery_images(product)
        return product

    def _save_gallery_images(self, product):
        delete_image_ids = set(self._delete_image_ids())
        if delete_image_ids:
            for product_image in product.catalog_images.filter(pk__in=delete_image_ids):
                product_image.image.delete(save=False)
                product_image.delete()

        uploaded_images = self.cleaned_data.get("images") or []
        last_image = product.catalog_images.order_by("-sort_order", "-id").first()
        next_order = (last_image.sort_order + 1) if last_image else 0
        new_product_images = []
        for index, uploaded_image in enumerate(uploaded_images):
            product_image = GiftingProductImage.objects.create(
                product=product,
                image=uploaded_image,
                alt_text=product.name,
                sort_order=next_order + index,
            )
            new_product_images.append(product_image)

        if not product.image and new_product_images:
            product.image = new_product_images[0].image
            product.save(update_fields=["image", "updated_at"])

        preview_image = None
        new_preview_index = self.cleaned_data.get("new_preview_index")
        if new_preview_index is not None and 0 <= new_preview_index < len(new_product_images):
            preview_image = new_product_images[new_preview_index]

        existing_preview_id = self.cleaned_data.get("existing_preview_image")
        if preview_image is None and existing_preview_id:
            preview_image = product.catalog_images.filter(pk=existing_preview_id).first()

        if preview_image is None:
            preview_image = product.catalog_images.filter(is_customization_preview=True).first()

        if preview_image is None:
            preview_image = product.catalog_images.first()

        product.catalog_images.update(is_customization_preview=False)
        if preview_image:
            preview_image.is_customization_preview = True
            preview_image.save(update_fields=["is_customization_preview"])
            product.image = preview_image.image
            product.save(update_fields=["image", "updated_at"])


class GiftingCustomizationForm(forms.ModelForm):
    class Meta:
        model = GiftingCustomization
        fields = (
            "logo_image",
            "custom_text",
            "quantity",
            "logo_x",
            "logo_y",
            "logo_size",
            "text_x",
            "text_y",
            "text_size",
            "text_orientation",
        )
        widgets = {
            "logo_image": forms.FileInput(attrs={"class": "form-control", "accept": "image/*", "data-gifting-logo-input": ""}),
            "custom_text": forms.TextInput(attrs={"class": "form-control", "placeholder": "Add initials, names, or a short blessing", "data-gifting-text-input": ""}),
            "quantity": forms.NumberInput(attrs={"class": "form-control", "min": "1", "data-gifting-quantity": ""}),
            "logo_x": forms.HiddenInput(attrs={"data-gifting-logo-x": ""}),
            "logo_y": forms.HiddenInput(attrs={"data-gifting-logo-y": ""}),
            "logo_size": forms.HiddenInput(attrs={"data-gifting-logo-size": ""}),
            "text_x": forms.HiddenInput(attrs={"data-gifting-text-x": ""}),
            "text_y": forms.HiddenInput(attrs={"data-gifting-text-y": ""}),
            "text_size": forms.HiddenInput(attrs={"data-gifting-text-size": ""}),
            "text_orientation": forms.RadioSelect(attrs={"class": "gifting-orientation-input", "data-gifting-text-orientation": ""}),
        }

    def __init__(self, *args, product=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.product = product
        minimum_quantity = product.minimum_order_quantity if product else 1
        self.fields["quantity"].widget.attrs["min"] = str(minimum_quantity)
        self.fields["quantity"].initial = minimum_quantity
        if not self.is_bound and not self.instance.pk:
            centered_defaults = {
                "logo_x": 50,
                "logo_y": 42,
                "logo_size": 28,
                "text_x": 50,
                "text_y": 50,
                "text_size": 42,
                "text_orientation": "vertical",
            }
            for field_name, value in centered_defaults.items():
                self.fields[field_name].initial = value
                self.initial[field_name] = value
                setattr(self.instance, field_name, value)

    def clean_logo_image(self):
        logo_image = self.cleaned_data.get("logo_image")
        _validate_uploaded_image(logo_image)
        return logo_image

    def clean_quantity(self):
        quantity = self.cleaned_data.get("quantity")
        minimum_quantity = self.product.minimum_order_quantity if self.product else 1
        if quantity is None or quantity < minimum_quantity:
            raise forms.ValidationError(f"Quantity must be at least {minimum_quantity}.")
        return quantity
