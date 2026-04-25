from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from django.core.management.base import BaseCommand
from django.utils import timezone

from heatmap.models import TouristPoint


@dataclass(frozen=True)
class Location:
    name: str
    lat: float
    lng: float


LOCATIONS: list[Location] = [
    # Issyk-Kul shore / nearby
    Location("Чолпон-Ата", 42.6516, 77.0815),
    Location("Бостери", 42.6502, 76.9965),
    Location("Тамчы", 42.5893, 76.7240),
    Location("Тюп", 42.7280, 78.3640),
    Location("Каракол", 42.4907, 78.3936),
    Location("Джети-Огуз", 42.3500, 78.2200),
    Location("Барскоон", 42.1200, 77.1700),
    Location("Боконбаево", 42.1079, 76.9946),
    Location("Каджи-Сай", 42.1417, 77.1783),
    Location("Корумду", 42.6160, 77.0400),
    Location("Орто-Токой (дамба)", 42.4310, 76.4980),
    # Cities / other tourist places
    Location("Бишкек", 42.8746, 74.6122),
    Location("Ала-Арча", 42.5630, 74.4860),
    Location("Ош", 40.5140, 72.8160),
    Location("Нарын", 41.4287, 75.9911),
    Location("Сон-Куль", 41.8200, 75.1500),
    Location("Токтогул", 41.8730, 72.9490),
    Location("Сары-Челек", 41.8760, 71.9500),
    Location("Арсланбоб", 41.3460, 72.9380),
    Location("Таш-Рабат", 40.8260, 75.2480),
]


class Command(BaseCommand):
    help = "Clear DB and insert ~100 hand-picked realistic demo points."

    def add_arguments(self, parser):
        parser.add_argument("--date", type=str, default="", help="YYYY-MM-DD. Default: today (local).")
        parser.add_argument("--clear", action="store_true", help="Delete existing points first (recommended).")

    def handle(self, *args, **options):
        if options["clear"]:
            deleted, _ = TouristPoint.objects.all().delete()
            self.stdout.write(self.style.WARNING(f"Cleared: {deleted}"))

        tz = timezone.get_current_timezone()
        if options["date"]:
            y, m, d = map(int, options["date"].split("-"))
            base_date = timezone.datetime(y, m, d).date()
        else:
            base_date = timezone.localdate()

        # 10 half-hour slots across the day (exactly on :00 / :30)
        slot_times = [
            (9, 0),
            (10, 30),
            (12, 0),
            (13, 30),
            (15, 0),
            (16, 30),
            (18, 0),
            (19, 30),
            (21, 0),
            (22, 30),
        ]

        # Location weights (counts) — Issyk-Kul shore higher than others
        base_counts = {
            "Чолпон-Ата": 180,
            "Бостери": 160,
            "Тамчы": 90,
            "Тюп": 70,
            "Каракол": 120,
            "Джети-Огуз": 85,
            "Барскоон": 55,
            "Боконбаево": 75,
            "Каджи-Сай": 60,
            "Корумду": 65,
            "Орто-Токой (дамба)": 40,
            "Бишкек": 140,
            "Ала-Арча": 110,
            "Ош": 95,
            "Нарын": 45,
            "Сон-Куль": 50,
            "Токтогул": 35,
            "Сары-Челек": 40,
            "Арсланбоб": 55,
            "Таш-Рабат": 30,
        }

        # Per-slot multipliers (daytime busier)
        multipliers = [0.65, 0.8, 0.95, 1.1, 1.15, 1.2, 1.1, 0.95, 0.8, 0.7]

        keep_names = {
            "Чолпон-Ата",
            "Бостери",
            "Каракол",
            "Бишкек",
            "Ала-Арча",
            "Ош",
            "Боконбаево",
            "Каджи-Сай",
            "Джети-Огуз",
            "Таш-Рабат",
        }

        keep_locs = [l for l in LOCATIONS if l.name in keep_names]
        batch: list[TouristPoint] = []
        for (h, mm), mul in zip(slot_times, multipliers, strict=True):
            observed_at = timezone.make_aware(datetime(base_date.year, base_date.month, base_date.day, h, mm), tz)
            for loc in keep_locs:
                c0 = base_counts.get(loc.name, 40)
                # небольшая детерминированная вариация, чтобы не было "идеально ровно"
                tweak = ((h * 7 + mm * 3 + int(loc.lat * 100) + int(loc.lng * 100)) % 17) - 8
                count = max(1, int((c0 + tweak) * mul))
                batch.append(
                    TouristPoint(
                        latitude=f"{loc.lat:.6f}",
                        longitude=f"{loc.lng:.6f}",
                        count=count,
                        observed_at=observed_at,
                    )
                )

        TouristPoint.objects.bulk_create(batch, batch_size=1000)
        self.stdout.write(self.style.SUCCESS(f"Created: {len(batch)} points ({base_date.isoformat()})"))

