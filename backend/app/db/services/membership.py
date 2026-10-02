import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.db.models import ProductionMember


def _membership_query(user_id: uuid.UUID, production_id: uuid.UUID):
    return select(ProductionMember).where(
        ProductionMember.user_id == user_id,
        ProductionMember.production_id == production_id,
    )


def get_membership(
    session: Session, user_id: uuid.UUID, production_id: uuid.UUID
) -> ProductionMember | None:
    return session.scalars(_membership_query(user_id, production_id)).one_or_none()


async def get_membership_async(
    session: AsyncSession, user_id: uuid.UUID, production_id: uuid.UUID
) -> ProductionMember | None:
    result = await session.scalars(_membership_query(user_id, production_id))
    return result.one_or_none()


def has_role(member: ProductionMember | None, *roles: str) -> bool:
    return member is not None and member.role in roles
