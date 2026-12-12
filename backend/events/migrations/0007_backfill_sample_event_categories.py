from django.db import migrations


def backfill_sample_events(apps, schema_editor):
    Event = apps.get_model("events", "Event")
    city_keywords = ("Ahmedabad", "Pune", "Chandigarh", "Delhi", "Mumbai")
    code_category_map = {
        "SAMPLE-2027-001": "Shows",
        "SAMPLE-2027-002": "Shows",
        "SAMPLE-2027-003": "Shows",
        "SAMPLE-2027-004": "Shows",
        "SAMPLE-2027-005": "Shows",
        "SAMPLE-2027-006": "Shows",
        "SAMPLE-2027-007": "Plays",
        "SAMPLE-2027-008": "Shows",
        "SAMPLE-2027-009": "Shows",
        "SAMPLE-2027-010": "Shows",
    }

    for event in Event.objects.all():
        updated_fields = []
        if event.event_code in code_category_map and event.category == "Other":
            event.category = code_category_map[event.event_code]
            updated_fields.append("category")
        if not event.city:
            for city in city_keywords:
                if city.lower() in (event.venue or "").lower():
                    event.city = city
                    updated_fields.append("city")
                    break
        if updated_fields:
            event.save(update_fields=updated_fields)


def backwards(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("events", "0006_seed_offers_and_backfill_bookings"),
    ]

    operations = [
        migrations.RunPython(backfill_sample_events, backwards),
    ]
