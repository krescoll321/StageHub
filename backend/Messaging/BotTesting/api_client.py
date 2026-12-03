import os
import httpx

class StageHubAPI:
    def __init__(self):
        self.base_url = os.getenv("STAGEHUB_API_URL", "http://127.0.0.1:8000")
        self.email = os.environ["STAGEHUB_BOT_EMAIL"]
        self.password = os.environ["STAGEHUB_BOT_PASSWORD"]
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=10.0)
        self._auth_cookie: str | None = None

    async def login(self):
        resp = await self.client.post(
            "/api/auth/login",
            data={"username": self.email, "password": self.password},
        )
        resp.raise_for_status()
        self._auth_cookie = resp.cookies.get("fastapiusersauth")
        if not self._auth_cookie:
            raise RuntimeError("Login succeeded, but no fastapiusersauth cookie was returned.")

    async def _get(self, path: str):
        if not self._auth_cookie:
            await self.login()
        headers = {"Cookie": f"fastapiusersauth={self._auth_cookie}"}
        resp = await self.client.get(path, headers=headers)
        if resp.status_code == 401:  # cookie expired; re-login once
            await self.login()
            headers = {"Cookie": f"fastapiusersauth={self._auth_cookie}"}
            resp = await self.client.get(path, headers=headers)
        resp.raise_for_status()
        return resp.json()

    async def get_rehearsals(self) -> list[dict]:
        return await self._get("/api/rehearsals")

    async def get_conflicts(self) -> list[dict]:
        return await self._get("/api/conflicts")