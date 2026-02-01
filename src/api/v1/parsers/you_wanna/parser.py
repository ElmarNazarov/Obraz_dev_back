from typing import Any, Dict, List


class YouWannaProductsParser:
    def parse_products(self, api_response: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Парсит данные с сайта
        """
        items = api_response.get("items") or api_response.get("data") or []
        if not isinstance(items, list):
            return []
        return items
