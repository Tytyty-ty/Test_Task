from django.urls import path
from api.views.task_list_create_view import TaskListCreateView
from api.views.task_detail_view import TaskDetailView

urlpatterns = [
    path('tasks/', TaskListCreateView.as_view(), name='task-list-create'),
    path('tasks/<int:task_id>/', TaskDetailView.as_view(), name='task-detail')
]
