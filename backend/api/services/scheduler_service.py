import asyncio
import logging
import random
from typing import Literal, TypeAlias
from django.utils import timezone as django_timezone
from api.repositories import TaskRepository
from api.services.task_service import TaskService
from constants import CAPTCHA_RETRY_DELAY_SECONDS, PROXY_STUBS, SCHEDULER_INTERVAL_SECONDS

logger = logging.getLogger(__name__)
ViewerResult: TypeAlias = Literal['ok', 'captcha', 'proxy_dead']


def run_viewer(model: str) -> ViewerResult:
	return random.choice(('ok', 'captcha', 'proxy_dead'))


class SchedulerService:
	@staticmethod
	async def run_once() -> int:
		now = django_timezone.now()
		await TaskRepository.expire_pending_tasks(now)
		await TaskRepository.complete_expired_running_tasks(now)
		task_ids = await TaskRepository.get_due_task_ids(now)
		claimed_tasks = 0

		for task_id in task_ids:
			if await TaskRepository.claim_task(task_id, now):
				claimed_tasks += 1
				await SchedulerService._run_claimed_task(task_id)
		return claimed_tasks

	@staticmethod
	async def run_forever(stop_event: asyncio.Event, interval: float = SCHEDULER_INTERVAL_SECONDS) -> None:
		while not stop_event.is_set():
			try:
				await SchedulerService.run_once()
			except asyncio.CancelledError:
				raise
			except Exception as e:
				logger.exception('Ошибка при выполнении run_once: %s', e)

			try:
				await asyncio.wait_for(stop_event.wait(), timeout=interval)
			except asyncio.TimeoutError:
				pass

	@staticmethod
	async def _run_claimed_task(task_id: int) -> None:
		task = await TaskService.get_task(task_id)
		if task is None:
			return

		while True:
			now = django_timezone.now()

			if now >= task.end_at:
				await TaskRepository.complete_task(task_id, now)
				return

			if not await TaskRepository.increment_attempts(task_id):
				await TaskRepository.fail_task(task_id, 'Лимит попыток превышен', now)
				return

			proxy = PROXY_STUBS[task.proxy_index]
			logger.info('Run viewer для %s. Прокся: %s', task.model, proxy)
			result = run_viewer(task.model)

			match result:
				case 'ok':
					return
				case 'captcha':
					if not await TaskRepository.increment_captcha_attempts(task_id):
						await TaskRepository.fail_task(task_id, 'Попыток CAPTCHA лимит превышен', now)
						return
					await asyncio.sleep(CAPTCHA_RETRY_DELAY_SECONDS)
				case 'proxy_dead':
					if not await TaskRepository.advance_proxy(task_id, len(PROXY_STUBS)):
						await TaskRepository.fail_task(task_id, 'Список прокси исчерпан', now)
						return
				case _:
					await TaskRepository.fail_task(task_id, f'Неожиданный результат viewer: {result}', now)
					return

			# локально переменная не меняется, второй раз запрашиваем с базы(в будущем может навредить из-за доп. запроса)
			task = await TaskService.get_task(task_id)
			if task is None:
				return
