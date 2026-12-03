# Файлы

## test_task_service.py - проверяет бизнес-логику создания задач и преобразования времени
## test_task_repository.py - проверяет работу с базой данных, валидацию и изменения состояния задач
## test_scheduler_service.py - проверяет запуск задач, повторных попыток и обработки ошибок
## test_models.py - проверяет создания модели и ограничений целостности данных
## test_serializers.py - проверяет корректность данных
## test_views.py - проверяет вьюхи


### Для запуска всех тестов используется команда:

python manage.py test api.tests

### Для запуска отдельных наборов:

python manage.py test api.tests.test_models
python manage.py test api.tests.test_task_service
python manage.py test api.tests.test_task_repository
python manage.py test api.tests.test_scheduler_service
python manage.py test api.tests.test_task_views
python manage.py test api.tests.test_serializer


### Перепись тестиков
1. TaskServiceTestCase:
- test_create_task_converts_client_time_to_utc
- test_create_task_rejects_nonexistent_local_time
- test_create_task_rejects_ambiguous_local_time


2. SchedulerServiceTestCase
- test_ok_keeps_task_running_until_window_end
- test_captcha_retries_until_attempt_limit_is_exceeded
- test_proxy_dead_advances_proxy_and_fails_when_list_is_exhausted

3. SchedulerConcurrencyTestCase
- test_two_cycles_do_not_start_same_task_twice

4. SchedulerBoundaryTestCase
- test_task_does_not_start_before_start_at
- test_task_starts_exactly_at_start_at
- test_task_expires_exactly_at_end_at
- test_expired_task_is_not_started
- test_completed_task_is_not_started_again
- test_failed_task_is_not_started_again

3. TaskRepositoryTestCase
- test_create_rejects_invalid_time_window
- test_create_preserves_field_validation_details
- test_create_rejects_server_managed_fields
- test_create_rejects_unknown_timezone
- test_list_tasks_returns_empty_list_when_no_tasks_exist
- test_list_tasks_returns_only_requested_page
- test_list_tasks_rejects_invalid_page_size
- test_get_task_returns_none_when_task_does_not_exist
- test_due_task_ids_returns_only_requested_batch
- test_claim_task_rejects_naive_datetime
- test_concurrent_claim_only_succeeds_once
- test_attempt_counters_increment_atomically_for_running_task
- test_captcha_attempts_stop_at_task_limit
- test_attempt_counter_does_not_exceed_small_integer_limit
- test_proxy_index_advances_only_within_proxy_list
- test_advance_proxy_rejects_invalid_proxy_count
- test_complete_task_requires_running_status_and_elapsed_window
- test_fail_task_requires_running_status_and_non_empty_reason
- test_expire_pending_tasks_only_updates_ended_tasks
- test_database_errors_are_wrapped_with_operation_context


4. TaskModelTestCase
- test_task_creation
- test_cannot_create_task_when_end_equals_start
- test_cannot_create_task_when_end_before_start


5. TaskViewTestCase
- test_task_list_create_view
- test_task_detail_view

6. SerializerTestCase
- test_valid_task_data
- test_model_is_required
- test_start_at_is_required
- test_end_at_is_required
- test_timezone_is_required
- test_invalid_datetime_format
- test_invalid_model_type
- test_invalid_timezone
- test_invalid_date_range