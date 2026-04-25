from __future__ import annotations

import math
import random
from datetime import datetime, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from heatmap.models import TouristPoint


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


class Command(BaseCommand):
    help = "Seed demo tourist points (Issyk-Kul + few hotspots)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=3, help="How many days back including today.")
        parser.add_argument("--per-slot", type=int, default=140, help="Points per 30-min slot (randomized).")
        parser.add_argument("--seed", type=int, default=7, help="Random seed.")
        parser.add_argument("--clear", action="store_true", help="Delete existing points first.")

    def handle(self, *args, **options):
        random.seed(options["seed"])

        if options["clear"]:
            deleted, _ = TouristPoint.objects.all().delete()
            self.stdout.write(self.style.WARNING(f"Cleared: {deleted}"))

        tz = timezone.get_current_timezone()
        today = timezone.localdate()

        # Basic country bounds to keep points sane.
        lat_lo, lat_hi = 39.2, 43.3
        lng_lo, lng_hi = 69.0, 80.3

        # Approximate Issyk-Kul lake as an ellipse. We will generate points
        # close to the shore (ring) and explicitly avoid points inside water.
        lake_center_lat = 42.45
        lake_center_lng = 77.25
        lake_a_lng = 0.78  # semi-axis along longitude (deg)
        lake_b_lat = 0.22  # semi-axis along latitude (deg)

        def is_inside_issyk_kul(lat: float, lng: float) -> bool:
            x = (lng - lake_center_lng) / lake_a_lng
            y = (lat - lake_center_lat) / lake_b_lat
            return (x * x + y * y) <= 1.0

        def sample_issyk_kul_shore():
            # Sample around ellipse border + small jitter.
            # Then push slightly outward (so points sit on/near shore, not inside water).
            theta = random.random() * math.tau

            border_lat = lake_center_lat + lake_b_lat * math.sin(theta)
            border_lng = lake_center_lng + lake_a_lng * math.cos(theta)

            # Outward normal direction from center.
            n_lat = border_lat - lake_center_lat
            n_lng = border_lng - lake_center_lng
            n_len = math.hypot(n_lat / lake_b_lat, n_lng / lake_a_lng) + 1e-6
            n_lat /= n_len
            n_lng /= n_len

            # Push outward and add jitter (degrees). Jitter is smaller than push.
            push = random.uniform(0.03, 0.09)
            jitter_lat = random.gauss(0, 0.015)
            jitter_lng = random.gauss(0, 0.035)

            lat = border_lat + n_lat * push + jitter_lat
            lng = border_lng + n_lng * push + jitter_lng

            lat = _clamp(lat, lat_lo, lat_hi)
            lng = _clamp(lng, lng_lo, lng_hi)

            # If we still landed inside water, push further outward.
            tries = 0
            while is_inside_issyk_kul(lat, lng) and tries < 6:
                lat = _clamp(lat + n_lat * 0.06, lat_lo, lat_hi)
                lng = _clamp(lng + n_lng * 0.10, lng_lo, lng_hi)
                tries += 1

            # Base counts higher around Issyk-Kul (tourist hotspot)
            base = 18 + int(220 * random.random())
            return lat, lng, base

        # Other hotspots: (lat, lng, weight, spread_km, base_max)
        hotspots = [
            (42.49, 78.39, 0.85, 22, 150),  # Karakol
            (42.875, 74.61, 0.70, 28, 130),  # Bishkek
            (40.53, 72.80, 0.55, 26, 110),  # Osh
            (42.62, 74.48, 0.60, 18, 120),  # Ala Archa
            (41.82, 75.15, 0.45, 20, 95),  # Son-Kul
            (40.83, 75.24, 0.35, 16, 90),  # Tash-Rabat
            (41.35, 72.93, 0.40, 18, 85),  # Arslanbob
        ]

        def sample_hotspot():
            lat, lng, w, spread_km, base_max = random.choices(
                hotspots, weights=[h[2] for h in hotspots], k=1
            )[0]

            dlat = (random.gauss(0, 1) * spread_km) / 111.0
            dlng = (random.gauss(0, 1) * spread_km) / (111.0 * math.cos(math.radians(lat)) + 1e-6)

            lat2 = _clamp(lat + dlat, lat_lo, lat_hi)
            lng2 = _clamp(lng + dlng, lng_lo, lng_hi)

            # Avoid points inside Issyk-Kul water even for general sampling.
            if is_inside_issyk_kul(lat2, lng2):
                lat2, lng2, _ = sample_issyk_kul_shore()

            base = 6 + int(base_max * (w**1.5) * random.random())
            return lat2, lng2, base

        def sample_point():
            # Heavily bias towards Issyk-Kul shore.
            if random.random() < 0.55:
                return sample_issyk_kul_shore()
            return sample_hotspot()

        created = 0
        for day_offset in range(options["days"]):
            d = today - timedelta(days=day_offset)
            slot = datetime(d.year, d.month, d.day, 0, 0, tzinfo=tz)
            for i in range(48):  # 00:00..23:30
                hour = slot.hour + slot.minute / 60.0
                peak = math.exp(-((hour - 14.5) ** 2) / (2 * 3.2**2))
                multiplier = 0.55 + 1.35 * peak

                n = max(40, int(options["per_slot"] * (0.65 + random.random()) * multiplier))
                batch = []
                for _ in range(n):
                    lat, lng, base = sample_point()
                    count = max(1, int(base * multiplier * (0.55 + random.random())))
                    batch.append(
                        TouristPoint(
                            latitude=f"{lat:.6f}",
                            longitude=f"{lng:.6f}",
                            count=count,
                            observed_at=slot,
                        )
                    )
                TouristPoint.objects.bulk_create(batch, batch_size=1000)
                created += len(batch)
                slot += timedelta(minutes=30)

        self.stdout.write(self.style.SUCCESS(f"Created: {created} points"))

