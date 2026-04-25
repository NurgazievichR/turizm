from __future__ import annotations

from datetime import datetime, time, timedelta

from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from .models import TouristPoint


def _parse_date(value: str | None) -> datetime.date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def _parse_time(value: str | None) -> time | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%H:%M").time()
    except ValueError:
        return None


@require_GET
def index(request):
    today = timezone.localdate()
    return render(
        request,
        "heatmap/index.html",
        {
            "default_date": today.isoformat(),
            "default_time_from": "00:00",
            "default_time_to": "23:30",
        },
    )


@require_GET
def points_api(request):
    date_str = request.GET.get("date")
    time_from_str = request.GET.get("from")
    time_to_str = request.GET.get("to")

    selected_date = _parse_date(date_str) or timezone.localdate()
    t_from = _parse_time(time_from_str) or time(0, 0)
    t_to = _parse_time(time_to_str) or time(23, 30)

    start_naive = datetime.combine(selected_date, t_from)
    end_naive = datetime.combine(selected_date, t_to)

    start = timezone.make_aware(start_naive, timezone.get_current_timezone())
    end = timezone.make_aware(end_naive, timezone.get_current_timezone())

    if end < start:
        start, end = end, start

    end_inclusive = end + timedelta(minutes=30)

    qs = TouristPoint.objects.filter(observed_at__gte=start, observed_at__lt=end_inclusive)

    points = []
    total_count = 0
    max_count = 0
    for p in qs.iterator():
        c = int(p.count)
        total_count += c
        if c > max_count:
            max_count = c
        points.append(
            {
                "lat": float(p.latitude),
                "lng": float(p.longitude),
                "count": c,
                "observed_at": timezone.localtime(p.observed_at).isoformat(),
            }
        )

    return JsonResponse(
        {
            "filters": {
                "date": selected_date.isoformat(),
                "from": t_from.strftime("%H:%M"),
                "to": t_to.strftime("%H:%M"),
            },
            "stats": {
                "points": len(points),
                "total_count": total_count,
                "max_point_count": max_count,
            },
            "points": points,
        }
    )
