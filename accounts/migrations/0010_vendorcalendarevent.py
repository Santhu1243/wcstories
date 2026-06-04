from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0009_weddingplan_selected_wedding_dates"),
    ]

    operations = [
        migrations.CreateModel(
            name="VendorCalendarEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_date", models.DateField()),
                ("title", models.CharField(max_length=160)),
                ("details", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "vendor",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="calendar_events",
                        to="accounts.vendor",
                    ),
                ),
            ],
            options={
                "ordering": ["event_date", "title", "-updated_at"],
            },
        ),
    ]
