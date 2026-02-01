import asyncio
from typing import Any, Dict, List

from src.logger import log
from src.api.v1.parsers.you_wanna.client import YouWannaClient


def normalize_product(row: Dict[str, Any]) -> Dict[str, Any]:
    """
    Приводим товар YOU WANNA к единому формату.
    """
    # базовые поля
    product_id = row.get("id")
    name = row.get("name") or ""

    # обычно код товара лежит здесь
    item_name = row.get("code") or ""
    description = row.get("description") or ""

    # цена
    price = row.get("result_price") or row.get("parrent_price") or 0

    # цвет
    color = ""
    color_obj = row.get("color") or {}
    if isinstance(color_obj, dict):
        color = color_obj.get("color_name") or color_obj.get("color_code") or ""

    # url (обычно лежит в row.product.product_url)
    url = ""
    product_obj = row.get("product") or {}
    if isinstance(product_obj, dict):
        path = product_obj.get("product_url") or ""
        if path:
            url = f"https://you-wanna.ru{path}"

    # изображения
    images: List[str] = []
    for key in ("img_first", "img_preview", "img_hover"):
        img = row.get(key)
        if img:
            images.append(f"https://you-wanna.ru/uploads/images/{img}")

    # итоговая нормализованная структура
    return {
        "id": product_id,
        "name": name,
        "item_name": item_name,
        "description": description,
        "item_catalog_type": "Unknown",
        "item_type": "Unknown",
        "composition": "",
        "gender": False,
        "color": color,
        "price": price,
        "url": url,
        "images": images,
    }


async def run_products() -> dict:
    log.system.info("YOU WANNA: начинаем выгрузку товаров...")

    client = YouWannaClient()
    data = await client.fetch_products(page=1, limit=32)

    count = int(data.get("count", 0))
    rows = data.get("rows") or []

    normalized_products: List[Dict[str, Any]] = []

    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                normalized_products.append(normalize_product(row))

    log.system.info(
        f"YOU WANNA: получено товаров rows={len(rows)}, нормализовано={len(normalized_products)}, count={count}"
    )

    # наружу отдаём только count
    # normalized_products остаются "в переменной" (можешь дальше сохранять в БД)
    return {"count": count}


if __name__ == "__main__":
    log.configure_logging()
    result = asyncio.run(run_products())
    print(result)
