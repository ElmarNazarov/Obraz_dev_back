import aiohttp


class YouWannaClient:
    def __init__(self):
        self.base_url = "https://you-wanna.ru"

    async def fetch_products(self, page: int = 1, limit: int = 32) -> dict:
        url = f"{self.base_url}/api/catalog/fetchproducts"

        payload = {
            "fakeCategory": [],
            "limit": limit,
            "page": page,
            "orderParam": "default",
            "filters": None,
            "getCount": True,
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as r:
                r.raise_for_status()
                return await r.json()
