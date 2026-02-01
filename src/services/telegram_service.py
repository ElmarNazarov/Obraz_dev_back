import asyncio

import requests

from src.config import settings
from src.logger import log


class TelegramService:
    def __init__(self):
        self.api_url = "https://api3.greensms.ru/telegram/send"
        self.user = settings.telegram.green_sms_user
        self.password = settings.telegram.green_sms_pass

    async def send_login_code(self, phone_number: str, code: str) -> bool:
        """
        Отправка SMS через GreenSMS.
        """
        try:
            clean_number = phone_number.lstrip("+")
            payload = {"user": self.user, "pass": self.password, "to": clean_number, "txt": code}

            response = await asyncio.to_thread(requests.post, self.api_url, data=payload)

            data = response.json()

            log.app.info("SMS код %s отправлен на номер %s, ответ: %s", code, phone_number, data)
            return True
        except Exception:
            log.app.exception("Ошибка при отправке SMS на %s", phone_number)
            return False
