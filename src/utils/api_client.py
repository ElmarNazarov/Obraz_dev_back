from json import JSONDecodeError
from typing import Any

import httpx


class ExternalAPIService:
    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        timeout: httpx.Timeout | None = None,
    ):
        self.base_url = base_url.rstrip("/")

        default_headers = {"Content-Type": "application/json"}
        if token:
            default_headers["Authorization"] = f"Bearer {token}"
        if headers:
            default_headers.update(headers)

        if timeout is None:
            timeout = httpx.Timeout(connect=10.0, read=30.0, write=10.0, pool=60.0)

        self.client = httpx.AsyncClient(headers=default_headers, timeout=timeout)

    def _parse_response(self, response: httpx.Response) -> dict[str, Any] | list[Any] | str:  # noqa: PLR0911
        """
        Разбор ответа API и получение его формата.
        :param response: Response-объект.
        :return: JSON Dict|List или str.
        """
        content = response.text.strip()

        if not content:
            return ""

        content_type = response.headers.get("content-type", "").lower()

        if "application/json" in content_type:
            try:
                return response.json()
            except JSONDecodeError:
                return content

        if any(text_type in content_type for text_type in ["text/plain", "text/html"]) and self._looks_like_json(
            content
        ):
            try:
                return response.json()
            except JSONDecodeError:
                return content

        if self._looks_like_json(content):
            try:
                return response.json()
            except JSONDecodeError:
                return content

        return content

    @staticmethod
    def _looks_like_json(content: str) -> bool:
        """
        Проверка на ответ похожий на JSON.

        :param content: Response-Объект (str).
        :return: True если контент выглядит как JSON, False иначе.
        """
        content = content.strip()

        if not content:
            return False

        return (content.startswith("{") and content.endswith("}")) or (
            content.startswith("[") and content.endswith("]")
        )

    async def get(
        self,
        endpoint: str,
        params: dict[str, str | int] | None = None,
        expect_json: bool = True,
    ) -> dict[str, Any] | list[Any] | str:
        """
        GET запрос.
        Обрабатывает JSON и plaintext ответы.
        :param endpoint: API эндпоинт.
        :param params: GET-параметры.
        :param expect_json:
            При True попытается получить JSON из ответа и вернет plaintext при ошибке.
        :return: JSON Dict/List при json-ответе, str иначе.
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        response = await self.client.get(url, params=params)
        response.raise_for_status()

        if expect_json:
            return self._parse_response(response)
        return response.text

    async def post(self, endpoint: str, body: dict[str, Any] | None, expect_json: bool = True) -> dict[str, Any] | str:
        """
        POST запрос.
        Обрабатывает JSON и plaintext ответы.
        :param endpoint: API эндпоинт.
        :param body: body-параметры.
        :param expect_json:
            При True попытается получить JSON из ответа и вернет plaintext при ошибке.
        :return: JSON Dict/List при json-ответе, str иначе.
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        response = await self.client.post(url, json=body)
        response.raise_for_status()

        if expect_json:
            return self._parse_response(response)
        return response.text

    async def close(self):
        """Закрывает HTTP соединение."""
        await self.client.aclose()
