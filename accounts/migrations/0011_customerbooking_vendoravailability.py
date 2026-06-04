from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0010_vendorcalendarevent"),
    ]

    operations = [
        migrations.CreateModel(
            name="CustomerBooking",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("selected_date", models.DateField(db_index=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "customer",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="booking_searches",
                        to="accounts.customer",
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["selected_date", "customer"], name="customer_booking_lookup_idx"),
                ],
            },
        ),
        migrations.CreateModel(
            name="VendorAvailability",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("available_date", models.DateField(db_index=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "vendor",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="availability_dates",
                        to="accounts.vendor",
                    ),
                ),
            ],
            options={
                "ordering": ["available_date", "vendor_id"],
                "indexes": [
                    models.Index(fields=["available_date", "vendor"], name="vendor_avail_lookup_idx"),
                ],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("vendor", "available_date"),
                        name="unique_vendor_availability_date",
                    ),
                ],
            },
        ),
    ]
