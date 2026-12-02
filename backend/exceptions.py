from typing import NoReturn
from django.core.exceptions import ValidationError
from django.db import DatabaseError

class InvalidTaskDataError(ValidationError):
    def __init__(self, message: str, details: dict[str, list[str]] | None = None):
        self.details = details or {}
        super().__init__(self.details or message)

class TaskPersistenceError(RuntimeError):
    pass

def raise_persistence_error(operation: str, error: DatabaseError) -> NoReturn:
    raise TaskPersistenceError(f'Не удалось выполнить операцию: {operation}') from error