from django.db import models
from users.models import User


class Alert(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
    title = models.CharField(max_length=100)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    request = models.ForeignKey('requests_app.WasteRequest', null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name='alerts')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Alert for {self.user.username}: {self.title}"

    class Meta:
        ordering = ['-created_at']
