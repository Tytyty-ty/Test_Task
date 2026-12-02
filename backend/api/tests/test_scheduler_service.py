import datetime
from unittest.mock import AsyncMock, patch
from asgiref.sync import async_to_sync
from django.test import TestCase
from django.utils import timezone as django_timezone
from api.models import Task, TaskStatus
from api.services.scheduler_service import SchedulerService
from constants import MAX_CAPTCHA_ATTEMPTS, PROXY_STUBS


class SchedulerServiceTestCase(TestCase):
    def setUp(self):
        self.now = django_timezone.now().replace(microsecond=0)

        self.task = Task.objects.create(model='test-model',
            start_at=self.now - datetime.timedelta(seconds=1), end_at=self.now + datetime.timedelta(hours=1),
            timezone='Europe/Moscow'
        )

    def test_ok_keeps_task_running_until_window_end(self):
        with patch('api.services.scheduler_service.django_timezone.now', return_value=self.now):
            with patch('api.services.scheduler_service.run_viewer', return_value='ok'):
                claimed_count = async_to_sync(SchedulerService.run_once)()

        self.task.refresh_from_db()

        self.assertEqual(claimed_count, 1)
        self.assertEqual(self.task.status, TaskStatus.RUNNING)
        self.assertEqual(self.task.attempts, 1)

        with patch('api.services.scheduler_service.django_timezone.now', return_value=self.task.end_at):
            async_to_sync(SchedulerService.run_once)()

        self.task.refresh_from_db()

        self.assertEqual(self.task.status, TaskStatus.COMPLETED)

    def test_captcha_retries_until_attempt_limit_is_exceeded(self):
        with patch('api.services.scheduler_service.django_timezone.now', return_value=self.now):
            with patch('api.services.scheduler_service.run_viewer', side_effect=['captcha'] * (MAX_CAPTCHA_ATTEMPTS + 1)) as viewer:
                with patch('api.services.scheduler_service.asyncio.sleep', new_callable=AsyncMock):
                    claimed_count = async_to_sync(SchedulerService.run_once)()

        self.task.refresh_from_db()

        self.assertEqual(claimed_count, 1)
        self.assertEqual(viewer.call_count, MAX_CAPTCHA_ATTEMPTS + 1)
        self.assertEqual(self.task.attempts, MAX_CAPTCHA_ATTEMPTS + 1)
        self.assertEqual(self.task.captcha_attempts, MAX_CAPTCHA_ATTEMPTS)
        self.assertEqual(self.task.status, TaskStatus.FAILED)
        self.assertEqual(self.task.error_reason,'Попыток CAPTCHA лимит превышен')

    def test_proxy_dead_advances_proxy_and_fails_when_list_is_exhausted(self):
        with patch('api.services.scheduler_service.django_timezone.now', return_value=self.now):
            with patch('api.services.scheduler_service.run_viewer', side_effect=['proxy_dead'] * len(PROXY_STUBS)) as viewer:
                claimed_count = async_to_sync(SchedulerService.run_once)()

        self.task.refresh_from_db()
        self.assertEqual(claimed_count, 1)
        self.assertEqual(viewer.call_count, len(PROXY_STUBS))
        self.assertEqual(self.task.proxy_index, len(PROXY_STUBS) - 1)
        self.assertEqual(self.task.attempts, len(PROXY_STUBS))
        self.assertEqual(self.task.status, TaskStatus.FAILED)
        self.assertEqual(self.task.error_reason,'Список прокси исчерпан')
