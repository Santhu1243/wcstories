from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0007_weddingplan_cuisine_preferences_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="VendorPhoto",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("image", models.FileField(upload_to="vendor_photos/")),
                ("uploaded_at", models.DateTimeField(auto_now_add=True)),
                (
                    "vendor",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="photos", to="accounts.vendor"),
                ),
            ],
            options={
                "ordering": ["-uploaded_at"],
            },
        ),
    ]
