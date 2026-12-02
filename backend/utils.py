from datetime import datetime, timezone
from zoneinfo import ZoneInfo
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