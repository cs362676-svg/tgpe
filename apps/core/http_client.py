import httpx
from typing import Optional

class HTTPClient:
    def __init__(self, proxy: Optional[str] = None, timeout=30):
        self.proxy = proxy
        self.timeout = timeout

    async def get(self, url: str) -> Optional[str]:
        try:
            async with httpx.AsyncClient(proxy=self.proxy, timeout=self.timeout) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                return resp.text
        except Exception as e:
            print(f"HTTPClient error: {e}")
            return None
