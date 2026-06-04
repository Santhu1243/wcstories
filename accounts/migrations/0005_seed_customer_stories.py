from django.db import migrations


def seed_customer_stories(apps, schema_editor):
    CustomerStory = apps.get_model("accounts", "CustomerStory")

    if CustomerStory.objects.exists():
        return

    CustomerStory.objects.bulk_create(
        [
            CustomerStory(
                title="An Elegant Garden Celebration",
                description="A floral-forward evening ceremony with candlelit dining, intimate guest seating, and a soft pastel palette that felt warm and luxurious without exceeding the couple's target budget.",
                customer_name="Aarav & Meera",
                category="traditional",
            ),
            CustomerStory(
                title="Beachside Sunset Wedding",
                description="From welcome cocktails to a sea-view mandap setup, this destination wedding balanced relaxed coastal charm with premium hospitality and beautifully timed sunset photography.",
                customer_name="Rohan & Diya",
                category="destination",
            ),
            CustomerStory(
                title="Luxury Ballroom Reception",
                description="A grand ballroom transformation featuring crystal lighting, live food counters, and guest experiences designed for a large celebration while keeping every planning detail polished and streamlined.",
                customer_name="Kabir & Sana",
                category="luxury",
            ),
        ]
    )


def remove_customer_stories(apps, schema_editor):
    CustomerStory = apps.get_model("accounts", "CustomerStory")
    CustomerStory.objects.filter(
        title__in=[
            "An Elegant Garden Celebration",
            "Beachside Sunset Wedding",
            "Luxury Ballroom Reception",
        ]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0004_customerstory_weddingplan"),
    ]

    operations = [
        migrations.RunPython(seed_customer_stories, remove_customer_stories),
    ]
