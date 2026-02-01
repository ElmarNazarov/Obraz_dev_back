from enum import Enum
from typing import Any


class ErrorCode(Enum):
    """Коды ошибок для API"""

    NOT_FOUND = "NOT_FOUND"
    ALREADY_EXISTS = "ALREADY_EXISTS"
    OPERATION_ERROR = "OPERATION_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"


class AppError(Exception):
    """Базовая ошибка для всех ошибок доменов."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: ErrorCode | None = None,
        extra: dict[str, Any] | None = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.extra = extra or {}
        super().__init__(self.message)


class NotFoundError(AppError):
    """Базовый класс для всех NotFound (404)."""

    def __init__(self, resource: str, resource_id: str | int, error_code: ErrorCode | None = None):
        self.resource = resource
        self.resource_id = str(resource_id)
        message = f"{resource} с ID {self.resource_id} не найден"
        super().__init__(
            message=message,
            status_code=404,
            error_code=error_code or ErrorCode.NOT_FOUND,
            extra={"resource": resource, "resource_id": self.resource_id},
        )


class AlreadyExistsError(AppError):
    """Базовый класс для всех AlreadyExists (400 | 409)."""

    def __init__(self, resource: str, identifier: str | int, field_name: str = "ID"):
        self.resource = resource
        self.identifier = str(identifier)
        self.field_name = field_name
        message = f"{resource} с {field_name} '{self.identifier}' уже существует"
        super().__init__(
            message=message,
            status_code=409,
            error_code=ErrorCode.ALREADY_EXISTS,
            extra={"resource": resource, "identifier": self.identifier},
        )


class OperationError(AppError):
    """Базовый класс для всех OperationError (500)."""

    def __init__(self, resource: str, message: str | None = None, operation_name: str | None = None):
        self.resource = resource
        self.operation_name = operation_name
        default_message = message or f"Ошибка при работе с {resource}"
        extra = {"resource": resource}
        if operation_name:
            extra["operation"] = operation_name

        super().__init__(message=default_message, status_code=500, error_code=ErrorCode.OPERATION_ERROR, extra=extra)
