import asyncio
from django.core.management.base import BaseCommand
from api.services.scheduler_service import SchedulerService
from constants import SCHEDULER_INTERVAL_SECONDS

class Command(BaseCommand):
    help = 'Запускает асинхронный планировщик задач'
    def add_arguments(self, parser):
        parser.add_argument('--interval', type=float,
            default=SCHEDULER_INTERVAL_SECONDS, help='Интервал между проверками задач в секундах')

    def handle(self, *args, **options):
        interval = options['interval']
        self.stdout.write(self.style.SUCCESS(f'Планировщик запущен. Интервал: {interval} сек.'))

        try:
            asyncio.run(self.run_scheduler(interval))
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING('Планировщик остановлен.'))

    async def run_scheduler(self, interval: float):
        stop_event = asyncio.Event()
        await SchedulerService.run_forever(stop_event,
            interval=interval)