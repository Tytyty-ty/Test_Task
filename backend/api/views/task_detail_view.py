from adrf.views import APIView
from rest_framework.response import Response
from rest_framework import status
from api.services.task_service import TaskService
from api.serializers.task_read_serializer import TaskReadSerializer

class TaskDetailView(APIView):

    async def get(self, request, task_id: int):
        task = await TaskService.get_task(task_id)

        if task is None:
            return Response({'detail': 'Задача не найдена.'}, status=status.HTTP_404_NOT_FOUND)

        return Response(TaskReadSerializer(task).data, status=status.HTTP_200_OK)