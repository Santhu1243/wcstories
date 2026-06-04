from django.db import migrations, models


def copy_existing_wedding_date_to_selected_dates(apps, schema_editor):
    WeddingPlan = apps.get_model("accounts", "WeddingPlan")

    for plan in WeddingPlan.objects.all().only("id", "wedding_date", "selected_wedding_dates"):
        if plan.wedding_date and not plan.selected_wedding_dates:
            plan.selected_wedding_dates = plan.wedding_date.isoformat()
            plan.save(update_fields=["selected_wedding_dates"])


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0008_vendorphoto"),
    ]

    operations = [
        migrations.AddField(
            model_name="weddingplan",
            name="selected_wedding_dates",
            field=models.TextField(blank=True),
        ),
        migrations.RunPython(copy_existing_wedding_date_to_selected_dates, migrations.RunPython.noop),
    ]
