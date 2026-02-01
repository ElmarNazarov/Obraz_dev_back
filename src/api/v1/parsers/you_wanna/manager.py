import asyncio
from src.logger import log

from src.api.v1.parsers.you_wanna.client import YouWannaClient


class YouWannaProductsManager:
    def __init__(self, interval_seconds: int = 300):
        self.client = YouWannaClient()
        self.interval_seconds = interval_seconds

        self._task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()

    async def start(self):
        if self._task and not self._task.done():
            log.system.warning("Менеджер YOU WANNA уже запущен, повторный старт пропущен")
            return

        self._stop_event.clear()
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self):
        self._stop_event.set()

        if self._task:
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _run_loop(self):
        while not self._stop_event.is_set():
            try:
                log.system.info("YOU WANNA: начинаем выгрузку товаров...")

                # пример: всегда грузим 1 страницу
                data = await self.client.fetch_products(page=1, limit=32)

                items = data.get("items", [])
                log.system.info(f"YOU WANNA: успешно получено товаров: {len(items)}")

            except Exception:
                log.system.exception("YOU WANNA: ошибка при получении товаров")

            # спим, но даём возможность остановиться быстро
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=self.interval_seconds)
            except asyncio.TimeoutError:
                continue


_manager: YouWannaProductsManager | None = None


def get_you_wanna_manager() -> YouWannaProductsManager:
    global _manager
    if _manager is None:
        _manager = YouWannaProductsManager(interval_seconds=300)
    return _manager
