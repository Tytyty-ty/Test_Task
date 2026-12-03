import datetime
from asgiref.sync import async_to_sync
from django.test import TestCase
from exceptions import InvalidTaskDataError
from api.services.task_service import TaskService

class TaskServiceTestCase(TestCase):
    def test_create_task_converts_client_time_to_utc(self):
        task = async_to_sync(TaskService.create_task)(model='test-model',
            start_at=datetime.datetime(2026, 1, 1, 12), end_at=datetime.datetime(2026, 1, 1, 13),
            client_timezone='Europe/Moscow')

        self.assertEqual(task.start_at,
            datetime.datetime(2026, 1, 1, 9, tzinfo=datetime.timezone.utc))
        self.assertEqual(task.end_at,
            datetime.datetime(2026, 1, 1, 10, tzinfo=datetime.timezone.utc))
        
        self.assertEqual(task.timezone, 'Europe/Moscow')

    def test_create_task_rejects_nonexistent_local_time(self):
        with self.assertRaises(InvalidTaskDataError):
            async_to_sync(TaskService.create_task)(model='test-model',
                start_at=datetime.datetime(2026, 3, 29, 2, 30), end_at=datetime.datetime(2026, 3, 29, 4, 0),
                client_timezone='Europe/Berlin')

    def test_create_task_rejects_ambiguous_local_time(self):
        with self.assertRaises(InvalidTaskDataError):
            async_to_sync(TaskService.create_task)(model='test-model',
                start_at=datetime.datetime(2026, 10, 25, 2, 30), end_at=datetime.datetime(2026, 10, 25, 4, 0),
                client_timezone='Europe/Berlin')
