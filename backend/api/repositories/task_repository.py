from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.db.models import F
from django.utils import timezone as django_timezone
from api import (
    DEFAULT_QUERY_LIMIT,
    InvalidTaskDataError,
    MAX_CAPTCHA_ATTEMPTS,
    MAX_COUNTER_VALUE,
    MAX_PROXY_COUNT,
    MAX_QUERY_LIMIT,
    MIN_NON_NEGATIVE_INTEGER,
    MIN_POSITIVE_INTEGER,
    raise_persistence_error as _raise_persistence_error,
)
from api.models import Task, TaskStatus

class TaskRepository:
    @staticmethod
    def _validate_task_id(task_id: int) -> None:
        if (isinstance(task_id, bool)) or (not isinstance(task_id, int)) or (task_id < MIN_POSITIVE_INTEGER):
            raise InvalidTaskDataError('task_id должен быть положительным целым числом', details={'task_id': ['Укажите положительный целый ID.']})

    @staticmethod
    def _validate_limit(limit: int) -> None:
        if (isinstance(limit, bool)) or (not isinstance(limit, int)) or (not MIN_POSITIVE_INTEGER <= limit <= MAX_QUERY_LIMIT):
            raise InvalidTaskDataError(f'limit должен быть целым числом от {MIN_POSITIVE_INTEGER} до {MAX_QUERY_LIMIT}',
                details={'limit': [f'Допустимый диапазон: {MIN_POSITIVE_INTEGER}..{MAX_QUERY_LIMIT}.']})

    @staticmethod
    def _validate_offset(offset: int) -> None:
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < MIN_NON_NEGATIVE_INTEGER:
            raise InvalidTaskDataError('offset должен быть неотрицательным целым числом',
                details={'offset': [f'Укажите целое число не меньше {MIN_NON_NEGATIVE_INTEGER}.']})

    @staticmethod
    def _validate_datetime(value: datetime, field_name: str) -> None:
        if (not isinstance(value, datetime)) or django_timezone.is_naive(value):
            raise InvalidTaskDataError(f'{field_name} должен содержать время с часовым поясом')

    @staticmethod
    async def create_task(**fields: Any) -> Task:
        allowed_fields = {'model', 'start_at', 'end_at', 'timezone'}
        unexpected_fields = fields.keys() - allowed_fields
        if unexpected_fields:
            raise InvalidTaskDataError('Переданы поля, недоступные при создании задания',
                details={'fields': [f'Недопустимое поле: {field}.' for field in sorted(unexpected_fields)]})

        try:
            task = Task(**fields)
            task.clean_fields()
        except ValidationError as exc:
            raise InvalidTaskDataError('Поля задания недействительны', details=exc.message_dict) from exc
        
        except TypeError as exc:
            raise InvalidTaskDataError('Поля задания недействительны', details={'fields': [str(exc)]}) from exc

        TaskRepository._validate_datetime(task.start_at, 'start_at')
        TaskRepository._validate_datetime(task.end_at, 'end_at')

        if task.end_at <= task.start_at:
            raise InvalidTaskDataError('end_at должен быть после start_at', details={'end_at': ['Конец окна должен быть позже начала.']})

        try:
            ZoneInfo(task.timezone)

        except (TypeError, ValueError, ZoneInfoNotFoundError) as exc:
            raise InvalidTaskDataError('timezone должен быть действительной зоной IANA', details={'timezone': ['Укажите существующую IANA timezone.']}
            ) from exc

        try:
            await task.asave(force_insert=True)
            return task
        
        except DatabaseError as exc:
            _raise_persistence_error('создать задание', exc)

    @staticmethod
    async def list_tasks(limit: int = DEFAULT_QUERY_LIMIT, offset: int = 0) -> list[Task]:
        TaskRepository._validate_limit(limit)
        TaskRepository._validate_offset(offset)

        try:
            query = Task.objects.order_by('-created_at', '-id')[offset:offset + limit]
            return [task async for task in query]
        
        except DatabaseError as exc:
            _raise_persistence_error('получить список заданий', exc)

    @staticmethod
    async def get_task(task_id: int) -> Task | None:
        TaskRepository._validate_task_id(task_id)

        try:
            return await Task.objects.filter(id=task_id).afirst()
        
        except DatabaseError as exc:
            _raise_persistence_error('получить задание', exc)

    @staticmethod
    async def increment_attempts(task_id: int) -> bool:
        TaskRepository._validate_task_id(task_id)
        try:
            updated = await Task.objects.filter(id=task_id,
                status=TaskStatus.RUNNING, attempts__lt=MAX_COUNTER_VALUE
            ).aupdate(
                attempts=F('attempts') + MIN_POSITIVE_INTEGER
            )
            return updated == 1
        
        except DatabaseError as exc:
            _raise_persistence_error('увеличить счётчики попыток', exc)

    @staticmethod
    async def increment_captcha_attempts(task_id: int) -> bool:
        TaskRepository._validate_task_id(task_id)
        try:
            updated = await Task.objects.filter(id=task_id,
                status=TaskStatus.RUNNING, captcha_attempts__lt=MAX_CAPTCHA_ATTEMPTS
            ).aupdate(
                captcha_attempts=F('captcha_attempts') + MIN_POSITIVE_INTEGER
            )
            return updated == 1
        except DatabaseError as exc:
            _raise_persistence_error('увеличить счётчик CAPTCHA retries', exc)

    @staticmethod
    async def advance_proxy(task_id: int, proxy_count: int) -> bool:
        TaskRepository._validate_task_id(task_id)
        if isinstance(proxy_count, bool) or (not isinstance(proxy_count, int)) or (not MIN_POSITIVE_INTEGER <= proxy_count <= MAX_PROXY_COUNT):
            raise InvalidTaskDataError(f'proxy_count должен быть целым числом от {MIN_POSITIVE_INTEGER} до {MAX_PROXY_COUNT}',
                details={'proxy_count': [f'Допустимый диапазон: {MIN_POSITIVE_INTEGER}..{MAX_PROXY_COUNT}.']})

        try:
            updated = await Task.objects.filter(id=task_id,
                status=TaskStatus.RUNNING,
                proxy_index__lt=proxy_count - MIN_POSITIVE_INTEGER
            ).aupdate(proxy_index=F('proxy_index') + MIN_POSITIVE_INTEGER)
            return updated == 1
        
        except DatabaseError as exc:
            _raise_persistence_error('переключить прокси', exc)

    @staticmethod
    async def get_due_task_ids(now: datetime, limit: int = DEFAULT_QUERY_LIMIT) -> list[int]:
        TaskRepository._validate_datetime(now, 'now')
        TaskRepository._validate_limit(limit)

        try:
            query = (
                Task.objects.filter(status=TaskStatus.PENDING,
                    start_at__lte=now, end_at__gt=now
                ).order_by('start_at', 'id')[:limit]
                .values_list('id', flat=True)
            )
            return [task_id async for task_id in query]
        
        except DatabaseError as exc:
            _raise_persistence_error('найти задания к запуску', exc)

    @staticmethod
    async def claim_task(task_id: int, now: datetime) -> bool:
        TaskRepository._validate_task_id(task_id)
        TaskRepository._validate_datetime(now, 'now')

        try:
            updated = await Task.objects.filter(id=task_id,
                status=TaskStatus.PENDING, start_at__lte=now,
                end_at__gt=now
            ).aupdate(
                status=TaskStatus.RUNNING, started_at=now)
            return updated == 1
        
        except DatabaseError as exc:
            _raise_persistence_error('захватить задание', exc)

    @staticmethod
    async def complete_task(task_id: int, now: datetime) -> bool:
        TaskRepository._validate_task_id(task_id)
        TaskRepository._validate_datetime(now, 'now')

        try:
            updated = await Task.objects.filter(id=task_id,
                status=TaskStatus.RUNNING, end_at__lte=now
            ).aupdate(
                status=TaskStatus.COMPLETED, finished_at=now
            )
            return updated == 1
        
        except DatabaseError as exc:
            _raise_persistence_error('завершить задание', exc)

    @staticmethod
    async def complete_expired_running_tasks(now: datetime) -> int:
        TaskRepository._validate_datetime(now, 'now')

        try:
            return await Task.objects.filter(status=TaskStatus.RUNNING, end_at__lte=now
            ).aupdate(
                status=TaskStatus.COMPLETED, finished_at=now)
        
        except DatabaseError as exc:
            _raise_persistence_error('завершить задачи с истёкшим окном', exc)

    @staticmethod
    async def fail_task(task_id: int, reason: str, now: datetime) -> bool:
        TaskRepository._validate_task_id(task_id)
        TaskRepository._validate_datetime(now, 'now')
        if (not isinstance(reason, str)) or (not reason.strip()):
            raise InvalidTaskDataError('Для ошибки нужна непустая причина')

        try:
            updated = await Task.objects.filter(id=task_id,
                status=TaskStatus.RUNNING
            ).aupdate(
                status=TaskStatus.FAILED, error_reason=reason, finished_at=now)
            return updated == 1
        
        except DatabaseError as exc:
            _raise_persistence_error('завершить задание с статусом ошибка', exc)

    @staticmethod
    async def expire_pending_tasks(now: datetime) -> int:
        TaskRepository._validate_datetime(now, 'now')

        try:
            return await Task.objects.filter(status=TaskStatus.PENDING,
                end_at__lte=now
            ).aupdate(status=TaskStatus.EXPIRED,
                finished_at=now
            )
        
        except DatabaseError as exc:
            _raise_persistence_error('завершить просроченные задания', exc)