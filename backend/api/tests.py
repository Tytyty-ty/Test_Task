import datetime
from django.db import IntegrityError, transaction
from django.test import TestCase
from .models import Task

# Create your tests here.
class TaskModelTestCase(TestCase):
    def setUp(self):
        self.start_at = datetime.datetime(2026, 1, 1, 12, tzinfo=datetime.timezone.utc)
        self.task_data = {'model': 'test-model', 'start_at': self.start_at, 
                          'end_at': self.start_at + datetime.timedelta(hours=1), 'timezone': 'Europe/Moscow'}

    def test_task_creation(self):
        task = Task.objects.create(**self.task_data)

        self.assertEqual(task.status, Task.Status.PENDING)
        self.assertEqual(task.attempts, 0)
        self.assertEqual(task.captcha_attempts, 0)
        self.assertEqual(task.proxy_index, 0)
        self.assertEqual(task.error_reason, '')

    def test_cannot_create_task_when_end_equals_start(self):
        task_data = {**self.task_data, 'end_at': self.start_at}
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Task.objects.create(**task_data)

    def test_cannot_create_task_when_end_before_start(self):
        invalid_end = self.start_at - datetime.timedelta(seconds=1)
        task_data = {**self.task_data, 'end_at': invalid_end}
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Task.objects.create(**task_data)


