import datetime
import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, patch
from asgiref.sync import async_to_sync
from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase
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


class SchedulerConcurrencyTestCase(TransactionTestCase):
    def setUp(self):
        now = django_timezone.now()

        self.task = Task.objects.create(model='test-model',
            start_at=now - datetime.timedelta(minutes=1), end_at=now + datetime.timedelta(hours=1),
            timezone='Europe/Moscow', status=TaskStatus.PENDING)

    def run_cycle(self):
        close_old_connections()

        try:
            asyncio.run(SchedulerService.run_once())
        finally:
            close_old_connections()

    def test_two_cycles_do_not_start_same_task_twice(self):
        viewer_started = threading.Event()
        release_viewer = threading.Event()
        viewer_calls = []

        # не буду вытаскивать в утилиту, не хочу лишних файлов, пусть будет здесь
        def delayed_viewer(model):
            viewer_calls.append(model)
            viewer_started.set()

            if not release_viewer.wait(timeout=5):
                raise TimeoutError('Viewer не был освобождён вовремя')

            return 'ok'

        with patch('api.services.scheduler_service.run_viewer', side_effect=delayed_viewer):
            with ThreadPoolExecutor(max_workers=2) as executor:
                first_cycle = executor.submit(self.run_cycle)
                self.assertTrue(viewer_started.wait(timeout=5), 'Первый цикл не запустил задачу')
                second_cycle = executor.submit(self.run_cycle)

                try:
                    second_cycle.result(timeout=5)
                finally:
                    release_viewer.set()

                first_cycle.result(timeout=5)

        self.task.refresh_from_db()

        self.assertEqual(len(viewer_calls), 1)
        self.assertEqual(self.task.status, TaskStatus.RUNNING)


class SchedulerBoundaryTestCase(TestCase):
    def create_task(self, start_at, end_at, status=TaskStatus.PENDING):
        return Task.objects.create(model='test-model',
            start_at=start_at, end_at=end_at,
            timezone='Europe/Moscow', status=status)

    @patch('api.services.scheduler_service.run_viewer', return_value='ok')
    def test_task_does_not_start_before_start_at(self, viewer):
        now = django_timezone.now()

        task = self.create_task(
            start_at=now + datetime.timedelta(seconds=10),
            end_at=now + datetime.timedelta(hours=1))

        with patch('api.services.scheduler_service.django_timezone.now', return_value=now):
            async_to_sync(SchedulerService.run_once)()

        task.refresh_from_db()

        self.assertEqual(task.status, TaskStatus.PENDING)
        viewer.assert_not_called()

    @patch('api.services.scheduler_service.run_viewer', return_value='ok')
    def test_task_starts_exactly_at_start_at(self, viewer):
        now = django_timezone.now()

        task = self.create_task(start_at=now, end_at=now + datetime.timedelta(hours=1))
        with patch('api.services.scheduler_service.django_timezone.now', return_value=now):
            async_to_sync(SchedulerService.run_once)()

        task.refresh_from_db()

        self.assertEqual(task.status, TaskStatus.RUNNING)
        viewer.assert_called_once()

    @patch('api.services.scheduler_service.run_viewer')
    def test_task_expires_exactly_at_end_at(self, viewer):
        now = django_timezone.now()

        task = self.create_task(start_at=now - datetime.timedelta(hours=1),
            end_at=now)

        with patch('api.services.scheduler_service.django_timezone.now', return_value=now):
            async_to_sync(SchedulerService.run_once)()

        task.refresh_from_db()

        self.assertEqual(task.status, TaskStatus.EXPIRED)
        self.assertEqual(task.attempts, 0)
        viewer.assert_not_called()

    @patch('api.services.scheduler_service.run_viewer')
    def test_expired_task_is_not_started(self, viewer):
        now = django_timezone.now()

        task = self.create_task(start_at=now - datetime.timedelta(hours=2),
            end_at=now - datetime.timedelta(hours=1))

        with patch('api.services.scheduler_service.django_timezone.now', return_value=now):
            async_to_sync(SchedulerService.run_once)()

        task.refresh_from_db()

        self.assertEqual(task.status, TaskStatus.EXPIRED)
        self.assertEqual(task.attempts, 0)
        viewer.assert_not_called()

    @patch('api.services.scheduler_service.run_viewer')
    def test_completed_task_is_not_started_again(self, viewer):
        now = django_timezone.now()
        task = self.create_task(
            start_at = now - datetime.timedelta(minutes=1),
            end_at = now + datetime.timedelta(hours=1),
            status = TaskStatus.COMPLETED)

        with patch('api.services.scheduler_service.django_timezone.now', return_value = now):
            async_to_sync(SchedulerService.run_once)()

        task.refresh_from_db()

        self.assertEqual(task.status, TaskStatus.COMPLETED)
        viewer.assert_not_called()

    @patch('api.services.scheduler_service.run_viewer')
    def test_failed_task_is_not_started_again(self, viewer):
        now = django_timezone.now()

        task = self.create_task(start_at = now - datetime.timedelta(minutes = 1),
            end_at = now + datetime.timedelta(hours = 1), status=TaskStatus.FAILED)

        with patch('api.services.scheduler_service.django_timezone.now', return_value = now):
            async_to_sync(SchedulerService.run_once)()

        task.refresh_from_db()

        self.assertEqual(task.status, TaskStatus.FAILED)
        viewer.assert_not_called()