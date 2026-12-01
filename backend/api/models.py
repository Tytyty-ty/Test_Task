from django.db import models
from django.db.models import F, Q

# Create your models here.
class Task(models.Model):

    class Status(models.TextChoices):
        PENDING = 'pending', 'Ждёт запуска'
        RUNNING = 'running', 'Выполняется'
        COMPLETED = 'completed', 'Завершена'
        FAILED = 'failed', 'Ошибка'
        EXPIRED = 'expired', 'Истекло время'

    model = models.CharField(max_length=255)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    timezone = models.CharField(max_length=64)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    attempts = models.PositiveSmallIntegerField(default=0)
    captcha_attempts = models.PositiveSmallIntegerField(default=0)
    proxy_index = models.PositiveSmallIntegerField(default=0)
    error_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(end_at__gt=F('start_at')), name='task_end_after_start')]

    def __str__(self):
        return f'{self.model} ({self.status})'