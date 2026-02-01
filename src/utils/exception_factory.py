from src.handlers.exceptions import AlreadyExistsError, AppError, ErrorCode, NotFoundError, OperationError


class ExceptionFactory:
    """
    Фабрика для создания доменных ошибок.
    """

    def __init__(self, domain: str, domain_display_name: str):
        """
        Инициализация Фабрики.
        :param domain: Название домена.
        :param domain_display_name: Название домена для отображения.
        """
        self.domain = domain
        self.domain_display_name = domain_display_name
        self.exceptions: dict[str, type[AppError]] = {}

    def create_not_found(
        self, class_name: str | None = None, error_code: ErrorCode | None = None
    ) -> type[NotFoundError]:
        """
        Создает NotFoundError для указанного домена.
        Название класса: {domain.title() || class_name}NotFoundError.

        :param class_name: Название основной Модели домена.
        :param error_code: Код ошибки.
        :return: Класс NotFoundError.
        """
        class_name = class_name or f"{self.domain.title()}NotFoundError"
        domain_display = self.domain_display_name

        class DomainNotFoundError(NotFoundError):
            def __init__(self, resource_id: str | int):
                super().__init__(resource=domain_display, resource_id=resource_id, error_code=error_code)

        DomainNotFoundError.__name__ = class_name
        DomainNotFoundError.__qualname__ = class_name  # Для дебага
        self.exceptions[class_name] = DomainNotFoundError

        return DomainNotFoundError

    def create_already_exists(
        self,
        class_name: str | None = None,
        field_name: str | None = None,
    ) -> type[AlreadyExistsError]:
        """
        Создает AlreadyExistsError для указанного домена.
        Название класса: {domain.title() || class_name}AlreadyExistsError.
        :param class_name: Название основной Модели домена.
        :param field_name: Название поля для возвращения из ошибки.
        :return: Класс AlreadyExistsError.
        """
        class_name = class_name or f"{self.domain.title()}AlreadyExistsError"
        domain_display = self.domain_display_name

        class DomainAlreadyExistsError(AlreadyExistsError):
            def __init__(self, identifier: str | int):
                super().__init__(resource=domain_display, identifier=identifier, field_name=field_name)

        DomainAlreadyExistsError.__name__ = class_name
        DomainAlreadyExistsError.__qualname__ = class_name  # для дебага
        self.exceptions[class_name] = DomainAlreadyExistsError

        return DomainAlreadyExistsError

    def create_operation_error(
        self, class_name: str | None = None, default_message: str | None = None
    ) -> type[OperationError]:
        class_name = class_name or f"{self.domain.title()}OperationError"
        domain_display = self.domain_display_name
        default_msg = default_message or f"Ошибка при работе с {domain_display}."

        class DomainOperationError(OperationError):
            def __init__(self, message: str = default_msg, operation_name: str | None = None):
                super().__init__(resource=domain_display, message=message, operation_name=operation_name)

        DomainOperationError.__name__ = class_name
        DomainOperationError.__qualname__ = class_name
        self.exceptions[class_name] = DomainOperationError
        return DomainOperationError

    def get_all_exceptions(self) -> dict[str, type[AppError]]:
        """Возвращает все созданные ошибки для указанного домена."""
        return self.exceptions
