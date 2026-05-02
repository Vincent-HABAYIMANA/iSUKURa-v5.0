from django.db import models
from users.models import User
from requests_app.models import WasteRequest


class Pickup(models.Model):
    request = models.ForeignKey(WasteRequest, on_delete=models.CASCADE, related_name='pickups')
    collector = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pickups')
    assigned_time = models.DateTimeField(auto_now_add=True)
    accepted_time = models.DateTimeField(null=True, blank=True)
    completed_time = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Pickup #{self.id} - Request #{self.request.id} by {self.collector.username}"

    class Meta:
        ordering = ['-assigned_time']
