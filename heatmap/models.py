from django.db import models

class TouristPoint(models.Model):
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    count = models.PositiveIntegerField()
    observed_at = models.DateTimeField(db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["observed_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.observed_at.isoformat()} ({self.latitude}, {self.longitude}) x{self.count}"
