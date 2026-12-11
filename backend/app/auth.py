import os
import uuid

from fastapi import Depends
from fastapi_users import BaseUserManager, FastAPIUsers, UUIDIDMixin
from fastapi_users.authentication import AuthenticationBackend, CookieTransport, JWTStrategy
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.db.session import get_async_session

# session import above loads .env, so AUTH_SECRET is readable here
SECRET = os.environ["AUTH_SECRET"]
SESSION_SECONDS = 12 * 3600
# Plain-HTTP intranet servers (e.g. http://portneuf.cose.isu.edu:8080) must set COOKIE_SECURE=false
# so browsers do not drop the session cookie; keep True by default for HTTPS and localhost dev.
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").strip().lower() not in ("0", "false", "no")


class UserManager(UUIDIDMixin, BaseUserManager[User, uuid.UUID]):
    reset_password_token_secret = SECRET
    verification_token_secret = SECRET


async def get_user_db(session: AsyncSession = Depends(get_async_session)):
    yield SQLAlchemyUserDatabase(session, User)


async def get_user_manager(user_db: SQLAlchemyUserDatabase = Depends(get_user_db)):
    yield UserManager(user_db)


auth_backend = AuthenticationBackend(
    name="cookie",
    transport=CookieTransport(cookie_max_age=SESSION_SECONDS, cookie_secure=COOKIE_SECURE),
    get_strategy=lambda: JWTStrategy(secret=SECRET, lifetime_seconds=SESSION_SECONDS),
)

fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])
current_user = fastapi_users.current_user(active=True)
