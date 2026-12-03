from rest_framework import serializers
from constants import DEFAULT_QUERY_LIMIT, MAX_QUERY_LIMIT

class TaskListQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(required=False, min_value=1, max_value=MAX_QUERY_LIMIT, default=DEFAULT_QUERY_LIMIT)
    offset = serializers.IntegerField(required=False, min_value=0, default=0)