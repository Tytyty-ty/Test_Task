from adrf.views import APIView
from rest_framework.response import Response
from rest_framework import status
from api.serializers.task_create_serializer import TaskCreateSerializer
from api.serializers.task_list_query_serializer import TaskListQuerySerializer
from api.serializers.task_read_serializer import TaskReadSerializer
from api.services.task_service import TaskService

class TaskListCreateView(APIView):
    async def get(self, request):
        query_serializer = TaskListQuerySerializer(
            data=request.query_params
        )
        query_serializer.is_valid(raise_exception=True)

        tasks = await TaskService.list_tasks(limit=query_serializer.validated_data['limit'], offset=query_serializer.validated_data['offset'])

        return Response(TaskReadSerializer(tasks, many=True).data, status=status.HTTP_200_OK)

    async def post(self, request):
        serializer = TaskCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        task = await TaskService.create_task( model=data['model'],
            start_at=data['start_at'], end_at=data['end_at'],
            client_timezone=data['timezone'])

        return Response(TaskReadSerializer(task).data,
            status=status.HTTP_201_CREATED)



