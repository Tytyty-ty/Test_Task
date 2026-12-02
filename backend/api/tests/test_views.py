import datetime
from unittest.mock import AsyncMock, patch
from asgiref.sync import async_to_sync
from django.test import TestCase, AsyncClient
from django.utils import timezone as django_timezone
from api.models import Task


class TaskViewTestCase(TestCase):
    def setUp(self):
        self.client = AsyncClient()
        self.now = django_timezone.now().replace(microsecond=0)
        self.task = Task.objects.create( model='test-model',
            start_at=self.now + datetime.timedelta(hours=1), end_at=self.now + datetime.timedelta(hours=3), timezone='Europe/Moscow')

    def test_task_list_create_view(self):
        url = '/api/tasks/'

        with patch('api.views.task_list_create_view.TaskService.list_tasks', new_callable=AsyncMock, return_value=[self.task]) as list_tasks:
            response = async_to_sync(self.client.get)(url, {'limit': 10, 'offset': 0})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['model'], 'test-model')
        list_tasks.assert_awaited_once()

        create_data = {'model': 'new-model',
            'start_at': '2026-12-03T10:00:00', 'end_at': '2026-12-03T12:00:00',
            'timezone': 'Europe/Moscow'}

        with patch('api.views.task_list_create_view.TaskService.create_task', new_callable=AsyncMock, return_value=self.task) as create_task:
            response = async_to_sync(self.client.post)(url, data=create_data,
                content_type='application/json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['model'], 'test-model')
        create_task.assert_awaited_once()

        create_data['start_at'] = 'invalid-date'

        response = async_to_sync(self.client.post)(url,
            data=create_data, content_type='application/json')
        self.assertEqual(response.status_code, 400)

    def test_task_detail_view(self):
        url = f'/api/tasks/{self.task.id}/'
        with patch('api.views.task_detail_view.TaskService.get_task',
            new_callable=AsyncMock, return_value=self.task) as get_task:
            response = async_to_sync(self.client.get)(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], self.task.id)
        self.assertEqual(response.json()['model'], 'test-model')
        get_task.assert_awaited_once_with(self.task.id)

        with patch('api.views.task_detail_view.TaskService.get_task',
            new_callable=AsyncMock,return_value=None):
            response = async_to_sync(self.client.get)(url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(),
            {'detail': 'Задача не найдена.'})
