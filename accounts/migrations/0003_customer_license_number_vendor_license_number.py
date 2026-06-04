from django.db import migrations, models


def assign_license_numbers(apps, schema_editor):
    Customer = apps.get_model("accounts", "Customer")
    Vendor = apps.get_model("accounts", "Vendor")

    for customer in Customer.objects.filter(license_number__isnull=True):
        customer.license_number = f"CUS{customer.pk:08d}"
        customer.save(update_fields=["license_number"])

    for vendor in Vendor.objects.filter(license_number__isnull=True):
        vendor.license_number = f"VEN{vendor.pk:08d}"
        vendor.save(update_fields=["license_number"])


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_remove_customer_license_number_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="customer",
            name="license_number",
            field=models.CharField(blank=True, max_length=20, null=True, unique=True),
        ),
        migrations.AddField(
            model_name="vendor",
            name="license_number",
            field=models.CharField(blank=True, max_length=20, null=True, unique=True),
        ),
        migrations.RunPython(assign_license_numbers, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="customer",
            name="license_number",
            field=models.CharField(editable=False, max_length=20, unique=True),
        ),
        migrations.AlterField(
            model_name="vendor",
            name="license_number",
            field=models.CharField(editable=False, max_length=20, unique=True),
        ),
    ]
