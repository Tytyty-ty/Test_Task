import datetime
import asyncio
from unittest.mock import patch
from asgiref.sync import async_to_sync
from django.db import IntegrityError, OperationalError, transaction
from django.test import TestCase
from .repositories.task_repository import (
    MAX_CAPTCHA_ATTEMPTS,
    MAX_COUNTER_VALUE,
    MIN_NON_NEGATIVE_INTEGER,
    InvalidTaskDataError,
    TaskPersistenceError,
    TaskRepository,
)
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


class TaskRepositoryTestCase(TestCase):
    def setUp(self):
        self.now = datetime.datetime(2026, 1, 1, 12, tzinfo=datetime.timezone.utc)
        self.task_data = {
            'model': 'test-model',
            'start_at': self.now,
            'end_at': self.now + datetime.timedelta(hours=1),
            'timezone': 'Europe/Moscow',
        }

    def test_create_rejects_invalid_time_window(self):
        task_data = {**self.task_data, 'end_at': self.now}

        with self.assertRaises(InvalidTaskDataError):
            async_to_sync(TaskRepository.create_task)(**task_data)

    def test_create_preserves_field_validation_details(self):
        task_data = {**self.task_data, 'model': 'x' * 256}

        with self.assertRaises(InvalidTaskDataError) as error:
            async_to_sync(TaskRepository.create_task)(**task_data)

        self.assertIn('model', error.exception.details)

    def test_create_rejects_server_managed_fields(self):
        forbidden_fields = (
            {'status': Task.Status.RUNNING},
            {'attempts': 1},
            {'started_at': self.now},
        )

        for fields in forbidden_fields:
            with self.subTest(fields=fields):
                task_data = {**self.task_data, **fields}
                with self.assertRaises(InvalidTaskDataError):
                    async_to_sync(TaskRepository.create_task)(**task_data)

    def test_create_rejects_unknown_timezone(self):
        task_data = {**self.task_data, 'timezone': 'Not/A_Timezone'}

        with self.assertRaises(InvalidTaskDataError):
            async_to_sync(TaskRepository.create_task)(**task_data)

    def test_list_tasks_returns_empty_list_when_no_tasks_exist(self):
        tasks = async_to_sync(TaskRepository.list_tasks)()

        self.assertEqual(tasks, [])

    def test_list_tasks_returns_only_requested_page(self):
        tasks = [Task.objects.create(**self.task_data) for _ in range(3)]

        page = async_to_sync(TaskRepository.list_tasks)(limit=2, offset=1)

        self.assertEqual(len(page), 2)
        self.assertEqual([task.id for task in page], [tasks[1].id, tasks[0].id])

    def test_list_tasks_rejects_invalid_page_size(self):
        with self.assertRaises(InvalidTaskDataError):
            async_to_sync(TaskRepository.list_tasks)(limit=MIN_NON_NEGATIVE_INTEGER)

    def test_get_task_returns_none_when_task_does_not_exist(self):
        task = async_to_sync(TaskRepository.get_task)(task_id=999)

        self.assertIsNone(task)

    def test_due_task_ids_returns_only_requested_batch(self):
        tasks = [Task.objects.create(**self.task_data) for _ in range(3)]
        task_ids = async_to_sync(TaskRepository.get_due_task_ids)(self.now, limit=2)
        self.assertEqual(task_ids, [tasks[0].id, tasks[1].id])

    def test_claim_task_rejects_naive_datetime(self):
        naive_now = datetime.datetime(2026, 1, 1, 12)

        with self.assertRaises(InvalidTaskDataError):
            async_to_sync(TaskRepository.claim_task)(task_id=1, now=naive_now)

    def test_concurrent_claim_only_succeeds_once(self):
        task = Task.objects.create(**self.task_data)

        async def claim_concurrently():
            return await asyncio.gather(
                TaskRepository.claim_task(task.id, self.now),
                TaskRepository.claim_task(task.id, self.now),
            )

        results = async_to_sync(claim_concurrently)()

        self.assertCountEqual(results, [True, False])

    def test_attempt_counters_increment_atomically_for_running_task(self):
        task = Task.objects.create(**self.task_data)

        self.assertFalse(async_to_sync(TaskRepository.increment_attempts)(task.id))
        self.assertTrue(async_to_sync(TaskRepository.claim_task)(task.id, self.now))
        self.assertTrue(async_to_sync(TaskRepository.increment_attempts)(task.id, captcha=True))
        self.assertTrue(async_to_sync(TaskRepository.increment_attempts)(task.id))
        task.refresh_from_db()
        self.assertEqual(task.attempts, 2)
        self.assertEqual(task.captcha_attempts, 1)

    def test_captcha_attempts_stop_at_task_limit(self):
        task = Task.objects.create(**self.task_data)
        self.assertTrue(async_to_sync(TaskRepository.claim_task)(task.id, self.now))

        for _ in range(MAX_CAPTCHA_ATTEMPTS):
            self.assertTrue(async_to_sync(TaskRepository.increment_attempts)(task.id, captcha=True))

        self.assertFalse(async_to_sync(TaskRepository.increment_attempts)(task.id, captcha=True))
        task.refresh_from_db()
        self.assertEqual(task.captcha_attempts, MAX_CAPTCHA_ATTEMPTS)
        self.assertEqual(task.attempts, MAX_CAPTCHA_ATTEMPTS)

    def test_attempt_counter_does_not_exceed_small_integer_limit(self):
        task = Task.objects.create(**self.task_data)
        self.assertTrue(async_to_sync(TaskRepository.claim_task)(task.id, self.now))
        task.attempts = MAX_COUNTER_VALUE
        task.save(update_fields=['attempts'])
        self.assertFalse(async_to_sync(TaskRepository.increment_attempts)(task.id))

    def test_proxy_index_advances_only_within_proxy_list(self):
        task = Task.objects.create(**self.task_data)

        self.assertFalse(async_to_sync(TaskRepository.advance_proxy)(task.id, proxy_count=2))
        self.assertTrue(async_to_sync(TaskRepository.claim_task)(task.id, self.now))
        self.assertTrue(async_to_sync(TaskRepository.advance_proxy)(task.id, proxy_count=2))
        self.assertFalse(async_to_sync(TaskRepository.advance_proxy)(task.id, proxy_count=2))
        task.refresh_from_db()
        self.assertEqual(task.proxy_index, 1)

    def test_advance_proxy_rejects_invalid_proxy_count(self):
        with self.assertRaises(InvalidTaskDataError):
            async_to_sync(TaskRepository.advance_proxy)(task_id=1, proxy_count=0)

    def test_complete_task_requires_running_status_and_elapsed_window(self):
        task = Task.objects.create(**self.task_data)
        self.assertFalse(async_to_sync(TaskRepository.complete_task)(task.id, self.now))
        self.assertTrue(
            async_to_sync(TaskRepository.claim_task)(task.id, self.now)
        )
        self.assertFalse(async_to_sync(TaskRepository.complete_task)(task.id, self.now))
        finish_time = self.now + datetime.timedelta(hours=1)
        self.assertTrue(async_to_sync(TaskRepository.complete_task)(task.id, finish_time))
        self.assertFalse(async_to_sync(TaskRepository.complete_task)(task.id, finish_time))

    def test_fail_task_requires_running_status_and_non_empty_reason(self):
        task = Task.objects.create(**self.task_data)
        with self.assertRaises(InvalidTaskDataError):
            async_to_sync(TaskRepository.fail_task)(task.id, '  ', self.now)
        self.assertFalse(async_to_sync(TaskRepository.fail_task)(task.id, 'failed', self.now))
        self.assertTrue(async_to_sync(TaskRepository.claim_task)(task.id, self.now))
        self.assertTrue(async_to_sync(TaskRepository.fail_task)(task.id, 'viewer failed', self.now))
        self.assertFalse(async_to_sync(TaskRepository.fail_task)(task.id, 'again', self.now))

    def test_database_errors_are_wrapped_with_operation_context(self):
        with patch.object(Task.objects, 'order_by', side_effect=OperationalError('database unavailable')):
            with self.assertRaisesRegex(TaskPersistenceError, 'получить список заданий'):
                async_to_sync(TaskRepository.list_tasks)()


