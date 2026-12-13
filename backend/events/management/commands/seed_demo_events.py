from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from events.models import Event


class Command(BaseCommand):
    help = "Ensure demo events exist across Shows, Movies, Plays, Sports and all 5 cities."

    def handle(self, *args, **options):
        now = timezone.now()
        demo_events = [
            {
                "event_code": "MOV-2027-001",
                "title": "Mr. & Mrs. Grey",
                "description": "Mystery thriller screening in Dolby Atmos.",
                "venue": "PVR Elante Mall",
                "city": "Chandigarh",
                "category": "Movies",
                "start_time": now + timedelta(days=3),
                "ticket_price": Decimal("320.00"),
                "total_seats": 160,
                "available_seats": 140,
            },
            {
                "event_code": "MOV-2027-002",
                "title": "Midnight Monsoon",
                "description": "Indie drama premiere with director Q&A.",
                "venue": "INOX R-City",
                "city": "Mumbai",
                "category": "Movies",
                "start_time": now + timedelta(days=5),
                "ticket_price": Decimal("380.00"),
                "total_seats": 140,
                "available_seats": 120,
            },
            {
                "event_code": "SPT-2027-001",
                "title": "Ahmedabad T20 Clash",
                "description": "Evening floodlit T20 exhibition match.",
                "venue": "Narendra Modi Stadium",
                "city": "Ahmedabad",
                "category": "Sports",
                "start_time": now + timedelta(days=10),
                "ticket_price": Decimal("950.00"),
                "total_seats": 500,
                "available_seats": 420,
            },
            {
                "event_code": "SPT-2027-002",
                "title": "Delhi Pro Badminton Open",
                "description": "Quarterfinal evening session.",
                "venue": "Indira Gandhi Indoor Stadium",
                "city": "Delhi",
                "category": "Sports",
                "start_time": now + timedelta(days=12),
                "ticket_price": Decimal("650.00"),
                "total_seats": 300,
                "available_seats": 240,
            },
            {
                "event_code": "SHW-2027-001",
                "title": "Indie Acoustic Night",
                "description": "Live acoustic concert featuring indie artists.",
                "venue": "NCPA Tata Theatre",
                "city": "Mumbai",
                "category": "Shows",
                "start_time": now + timedelta(days=4),
                "ticket_price": Decimal("750.00"),
                "total_seats": 200,
                "available_seats": 165,
            },
            {
                "event_code": "PLY-2027-001",
                "title": "Waiting for Godot",
                "description": "Contemporary stage adaptation in two acts.",
                "venue": "Bal Gandharva Rang Mandir",
                "city": "Pune",
                "category": "Plays",
                "start_time": now + timedelta(days=7),
                "ticket_price": Decimal("450.00"),
                "total_seats": 120,
                "available_seats": 96,
            },
        ]

        created_count = 0
        for item in demo_events:
            _, created = Event.objects.get_or_create(
                event_code=item["event_code"], defaults=item
            )
            if created:
                created_count += 1
        self.stdout.write(self.style.SUCCESS(f"Demo events ready ({created_count} added)."))
