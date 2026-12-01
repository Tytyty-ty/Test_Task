### Предлагаемая структура

| Поле | Тип | Назначение |
|---|---|---|
| id | BigAutoField | Идентификатор |
| model | CharField | Название модели |
| start_at | DateTimeField | Начало окна, UTC |
| end_at | DateTimeField | Конец окна, UTC |
| timezone | CharField | Часовой пояс клиента |
| status | CharField | Статус задачи |
| attempts | PositiveSmallIntegerField | Общее количество попыток |
| captcha_attempts | PositiveSmallIntegerField | Количество CAPTCHA |
| proxy_index | PositiveSmallIntegerField | Индекс текущего прокси |
| error_reason | TextField | Причина ошибки |
| created_at | DateTimeField | Создание записи |
| started_at | DateTimeField | Фактический запуск |
| finished_at | DateTimeField | Завершение |

### Статусы для какой-либо задачи

pending - ожидает запуска
running - выполняется
completed - завершено
failed - ошибка
expired - просрочено