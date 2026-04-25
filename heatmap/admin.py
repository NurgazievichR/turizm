from django.contrib import admin

from .models import TouristPoint


@admin.register(TouristPoint)
class TouristPointAdmin(admin.ModelAdmin):
    list_display = ("observed_at", "latitude", "longitude", "count")
    list_filter = ("observed_at",)
    search_fields = ("latitude", "longitude")

from django.contrib import admin

# Register your models here.
