from rest_framework import serializers
from exceptions import InvalidTaskDataError
from utils import Utils

class TaskCreateSerializer(serializers.Serializer):
    model = serializers.CharField(max_length=255)
    start_at = serializers.CharField()
    end_at = serializers.CharField()
    timezone = serializers.CharField(max_length=64)

    def validate_start_at(self, value):
        return Utils.parse_client_datetime(value)

    def validate_end_at(self, value):
        return Utils.parse_client_datetime(value)

    def validate_timezone(self, value):
        try:
            return Utils.validate_timezone(value)
        
        except InvalidTaskDataError as exc:
            raise serializers.ValidationError(exc.details) from exc

    def validate(self, attrs):
        try:
            Utils.validate_date_range(attrs['start_at'], attrs['end_at'])

        except InvalidTaskDataError as exc:
            raise serializers.ValidationError(exc.details) from exc

        return attrs
