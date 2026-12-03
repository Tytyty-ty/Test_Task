from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from rest_framework import serializers
from api.models import Task
from exceptions import InvalidTaskDataError
from django.utils import timezone as django_timezone

class Utils:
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
    def parse_client_datetime(value: str) -> datetime:
        try:
            result = datetime.fromisoformat(value)
        except ValueError as exc:
            raise serializers.ValidationError(
                'Укажите дату и время в формате ISO 8601.') from exc

        if result.tzinfo is not None:
            raise serializers.ValidationError(
                'Передавайте локальное время без UTC-смещения. '
                'Часовой пояс указывается отдельно.')

        return result

    @staticmethod
    def format_datetime(value, instance: 'Task') -> str | None:
        client_timezone = ZoneInfo(instance.timezone)
        if value is None:
            return None
        return value.astimezone(client_timezone).isoformat()

    @staticmethod
    def validate_timezone(value: str) -> str:
        try:
            ZoneInfo(value)
            
        except (ZoneInfoNotFoundError, ValueError, TypeError) as exc:
            raise InvalidTaskDataError('Некорректный часовой пояс.',
                details={'timezone': ['Укажите существующий часовой пояс.']}) from exc

        return value

    @staticmethod
    def validate_date_range(start_at: datetime, end_at: datetime) -> None:
        if end_at <= start_at:
            raise InvalidTaskDataError('Некорректный диапазон дат.',
                details={'end_at': ['Время окончания должно быть позже времени начала.']})