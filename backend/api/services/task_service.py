from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from django.utils import timezone as django_timezone
from api import InvalidTaskDataError
from api.models import Task
from api.repositories import TaskRepository


class TaskService:
	@staticmethod
	def _to_utc(value: datetime, client_timezone: ZoneInfo, field_name: str) -> datetime:
		if not isinstance(value, datetime):
			raise InvalidTaskDataError(f'{field_name} должен быть датой и временем', details={field_name: ['Укажите дату и время.']})
		if django_timezone.is_aware(value):
			return value.astimezone(timezone.utc)

		local_time = value.replace(tzinfo=client_timezone, fold=0)
		utc_time = local_time.astimezone(timezone.utc)
		round_trip = utc_time.astimezone(client_timezone).replace(tzinfo=None)
		if round_trip != value:
			raise InvalidTaskDataError(f'{field_name} не существует в часовом поясе {client_timezone.key}', details={field_name: ['Это локальное время не существует из-за перехода часов.']})
		alternate_time = value.replace(tzinfo=client_timezone, fold=1)
		if alternate_time.utcoffset() != local_time.utcoffset():
			raise InvalidTaskDataError(f'{field_name} неоднозначен в часовом поясе {client_timezone.key}', details={field_name: ['Укажите время с UTC offset для устранения неоднозначности.']})


		return utc_time

	@staticmethod
	async def create_task(model: str, start_at: datetime, end_at: datetime, client_timezone: str) -> Task:
		try:
			timezone_info = ZoneInfo(client_timezone)

		except (TypeError, ValueError, ZoneInfoNotFoundError) as exc:
			raise InvalidTaskDataError('timezone должен быть действительной зоной IANA', details={'timezone': ['Укажите существующую IANA таймзону.']}) from exc
		
		start_at_utc = TaskService._to_utc(start_at, timezone_info, 'start_at')
		end_at_utc = TaskService._to_utc(end_at, timezone_info, 'end_at')

		if end_at_utc <= start_at_utc:
			raise InvalidTaskDataError('end_at должен быть позже start_at', details={'end_at': ['Укажите время окончания позже времени начала.']})

		return await TaskRepository.create_task(model=model,start_at=start_at_utc, end_at=end_at_utc, timezone=client_timezone)

	@staticmethod
	async def list_tasks(limit: int, offset: int) -> list[Task]:
		return await TaskRepository.list_tasks(limit=limit, offset=offset)

	@staticmethod
	async def get_task(task_id: int) -> Task | None:
		return await TaskRepository.get_task(task_id)
