import httpx


class WebhookClient:
    def __init__(self, timeout: float = 10.0):
        self._client = httpx.AsyncClient(timeout=timeout)

    async def post_json(self, url: str, payload: dict) -> dict:
        response = await self._client.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    async def close(self) -> None:
        await self._client.aclose()
