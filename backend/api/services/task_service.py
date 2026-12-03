from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from exceptions import InvalidTaskDataError
from api.models import Task
from api.repositories import TaskRepository
from utils import Utils

class TaskService:
	@staticmethod
	async def create_task(model: str, start_at: datetime, end_at: datetime, client_timezone: str) -> Task:
		try:
			timezone_info = ZoneInfo(client_timezone)

		except (TypeError, ValueError, ZoneInfoNotFoundError) as exc:
			raise InvalidTaskDataError('timezone должен быть действительной зоной IANA', details={'timezone': ['Укажите существующую IANA таймзону.']}) from exc
		
		start_at_utc = Utils._to_utc(start_at, timezone_info, 'start_at')
		end_at_utc = Utils._to_utc(end_at, timezone_info, 'end_at')

		if end_at_utc <= start_at_utc:
			raise InvalidTaskDataError('end_at должен быть позже start_at', details={'end_at': ['Укажите время окончания позже времени начала.']})

		return await TaskRepository.create_task(model=model,start_at=start_at_utc, end_at=end_at_utc, timezone=client_timezone)

	@staticmethod
	async def list_tasks(limit: int, offset: int) -> list[Task]:
		return await TaskRepository.list_tasks(limit=limit, offset=offset)

	@staticmethod
	async def get_task(task_id: int) -> Task | None:
		return await TaskRepository.get_task(task_id)
