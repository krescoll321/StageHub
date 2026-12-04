import os
import uuid
import httpx

# API client for interacting with the StageHub backend
class StageHubAPI:
    
    # Initialize the API client with the base URL and authentication credentials
    def __init__(self):
        self.base_url = os.getenv("STAGEHUB_API_URL", "http://127.0.0.1:8000")
        self.email = os.environ["STAGEHUB_BOT_EMAIL"]
        self.password = os.environ["STAGEHUB_BOT_PASSWORD"]
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=10.0)
        self._auth_cookie: str | None = None

    # Log in to the API
    async def login(self):
        resp = await self.client.post(
            "/api/auth/login",
            data={"username": self.email, "password": self.password},
        )
        resp.raise_for_status()
        self._auth_cookie = resp.cookies.get("fastapiusersauth")
        if not self._auth_cookie:
            raise RuntimeError("Login succeeded, but no fastapiusersauth cookie was returned.")

    # Make a GET request to the API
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

    # Make a POST request to the API
    async def _post(self, path: str, json: dict):
        if not self._auth_cookie:
            await self.login()
        headers = {"Cookie": f"fastapiusersauth={self._auth_cookie}"}
        resp = await self.client.post(path, json=json, headers=headers)
        if resp.status_code == 401:
            await self.login()
            headers = {"Cookie": f"fastapiusersauth={self._auth_cookie}"}
            resp = await self.client.post(path, json=json, headers=headers)
        resp.raise_for_status()
        return resp.json()

    # Calls the POST request to the API for linking to the messager
    async def link_messaging(self, email: str, messaging_id: int) -> dict:
        return await self._post(
            "/api/messaging/link",
            json={"email": email, "messagingId": messaging_id},
        )

    # GET requests to the API
    async def get_rehearsals(self) -> list[dict]:
        return await self._get("/api/rehearsals")

    async def get_rehearsal_attendance(self, rehearsal_id: uuid.UUID) -> list[dict]:
        return await self._get(f"/api/rehearsals/{rehearsal_id}/attendance")

    async def get_conflicts(self) -> list[dict]:
        return await self._get("/api/conflicts")

    async def get_user_by_messaging_id(self, messaging_id: int) -> dict | None:
        try:
            return await self._get(f"/api/messaging/user/{messaging_id}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise