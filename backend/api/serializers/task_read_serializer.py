from rest_framework import serializers
from api.models import Task
from utils import Utils

class TaskReadSerializer(serializers.Serializer):
    def to_representation(self, instance: Task):
        return {
            'id': instance.id, 'model': instance.model, 'start_at': Utils.format_datetime(instance.start_at, instance),
            'end_at': Utils.format_datetime(instance.end_at, instance), 'timezone': instance.timezone,
            'status': instance.status, 'attempts': instance.attempts,
            'captcha_attempts': instance.captcha_attempts, 'proxy_index': instance.proxy_index,
            'error_reason': instance.error_reason, 'created_at': Utils.format_datetime(instance.created_at, instance),
            'started_at': Utils.format_datetime(instance.started_at, instance), 'finished_at': Utils.format_datetime(instance.finished_at, instance)}