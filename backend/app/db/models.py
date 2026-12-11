import uuid
from datetime import date, datetime, time

from fastapi_users_db_sqlalchemy import SQLAlchemyBaseUserTableUUID
from sqlalchemy import (
    ARRAY,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin

ROLES = ("stage_manager", "production_team", "cast", "crew")
ACCOUNT_STATUSES = ("pending", "active", "removed")
PRODUCTION_STATUSES = ("planning", "active", "closed", "archived")
REHEARSAL_ORIGINS = ("manual", "solver", "imported")
ATTENDANCE_STATUSES = ("not_called", "called", "present", "late", "absent", "excused")


def one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=func.gen_random_uuid()
    )


# Anything about a person in a show points at production_members, not users.
# Those foreign keys are RESTRICT so deleting a member can't wipe their history.


class User(SQLAlchemyBaseUserTableUUID, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            one_of("account_status", ACCOUNT_STATUSES),
            name="account_status"
        ),
    )

    phone: Mapped[str | None]
    pronouns: Mapped[str | None]
    full_name: Mapped[str | None]
    email: Mapped[str | None]
    messaging_id: Mapped[int | None] = mapped_column(BigInteger, unique=True) # Unique ID for the user in the messaging system

    account_status: Mapped[str] = mapped_column(
        default="active",
        server_default="active"
    )


class PersonSensitive(TimestampMixin, Base):
    __tablename__ = "person_sensitive"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    allergies: Mapped[str | None] = mapped_column(Text)
    medical_notes: Mapped[str | None] = mapped_column(Text)
    emergency_contact_name: Mapped[str | None]
    emergency_contact_phone: Mapped[str | None]


class Production(TimestampMixin, Base):
    __tablename__ = "productions"
    __table_args__ = (
        UniqueConstraint("name", "season"),
        CheckConstraint(one_of("status", PRODUCTION_STATUSES), name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str]
    season: Mapped[str]
    status: Mapped[str] = mapped_column(default="planning", server_default="planning")
    timezone: Mapped[str] = mapped_column(
        default="America/Boise", server_default="America/Boise"
    )


class ShowCode(TimestampMixin, Base):
    __tablename__ = "show_codes"
    __table_args__ = (
        CheckConstraint(one_of("role_granted", ROLES), name="role_granted"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    production_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("productions.id", ondelete="CASCADE")
    )
    # stored uppercase; the API uppercases input before lookup
    code: Mapped[str] = mapped_column(unique=True)
    role_granted: Mapped[str]


class ProductionMember(TimestampMixin, Base):
    __tablename__ = "production_members"
    __table_args__ = (
        UniqueConstraint("user_id", "production_id"),
        CheckConstraint(one_of("role", ROLES), name="role"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )
    production_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("productions.id", ondelete="CASCADE")
    )
    role: Mapped[str]
    # NULL means the role's default permissions apply; the frontend's User Management edits this
    permissions: Mapped[list[str] | None] = mapped_column(ARRAY(Text))


class Character(TimestampMixin, Base):
    __tablename__ = "characters"
    __table_args__ = (UniqueConstraint("production_id", "name"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    production_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("productions.id", ondelete="CASCADE")
    )
    name: Mapped[str]


class Casting(TimestampMixin, Base):
    __tablename__ = "castings"
    __table_args__ = (UniqueConstraint("member_id", "character_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    member_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("production_members.id", ondelete="RESTRICT")
    )
    character_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("characters.id", ondelete="CASCADE")
    )


class Scene(TimestampMixin, Base):
    __tablename__ = "scenes"
    __table_args__ = (
        UniqueConstraint("production_id", "scene_label"),
        CheckConstraint("page_end >= page_start", name="page_range"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    production_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("productions.id", ondelete="CASCADE")
    )
    # text so "1.1.2" works; sort_order is what actually orders scenes
    scene_label: Mapped[str]
    title: Mapped[str | None]
    page_start: Mapped[int | None]
    page_end: Mapped[int | None]
    sort_order: Mapped[int]
    est_minutes: Mapped[int | None]


class SceneCharacter(Base):
    __tablename__ = "scene_characters"

    scene_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scenes.id", ondelete="CASCADE"), primary_key=True
    )
    character_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("characters.id", ondelete="CASCADE"), primary_key=True
    )


class Conflict(TimestampMixin, Base):
    __tablename__ = "conflicts"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="time_range"),
        Index("ix_conflicts_member_id_conflict_date", "member_id", "conflict_date"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    member_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("production_members.id", ondelete="RESTRICT")
    )
    conflict_date: Mapped[date]
    start_time: Mapped[time]
    end_time: Mapped[time]
    is_hard: Mapped[bool] = mapped_column(default=True, server_default="true")
    note: Mapped[str | None] = mapped_column(Text)


class RehearsalSlot(TimestampMixin, Base):
    __tablename__ = "rehearsal_slots"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="time_range"),
        Index("ix_rehearsal_slots_production_id_slot_date", "production_id", "slot_date"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    production_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("productions.id", ondelete="CASCADE")
    )
    slot_date: Mapped[date]
    start_time: Mapped[time]
    end_time: Mapped[time]
    room: Mapped[str | None]


class Rehearsal(TimestampMixin, Base):
    __tablename__ = "rehearsals"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="time_range"),
        CheckConstraint(one_of("origin", REHEARSAL_ORIGINS), name="origin"),
        Index("ix_rehearsals_production_id_event_date", "production_id", "event_date"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    production_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("productions.id", ondelete="CASCADE")
    )
    event_date: Mapped[date]
    start_time: Mapped[time]
    end_time: Mapped[time]
    room: Mapped[str | None]
    origin: Mapped[str] = mapped_column(default="manual", server_default="manual")


class RehearsalScene(Base):
    __tablename__ = "rehearsal_scenes"

    rehearsal_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rehearsals.id", ondelete="CASCADE"), primary_key=True
    )
    scene_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scenes.id", ondelete="CASCADE"), primary_key=True
    )


class RehearsalCall(TimestampMixin, Base):
    __tablename__ = "rehearsal_calls"
    __table_args__ = (
        UniqueConstraint("rehearsal_id", "member_id"),
        CheckConstraint(
            "release_time IS NULL OR release_time > call_time", name="release_after_call"
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    rehearsal_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rehearsals.id", ondelete="CASCADE")
    )
    member_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("production_members.id", ondelete="RESTRICT")
    )
    call_time: Mapped[time]
    # NULL means released at the end of the rehearsal
    release_time: Mapped[time | None]


class Attendance(TimestampMixin, Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("rehearsal_id", "member_id"),
        CheckConstraint(one_of("status", ATTENDANCE_STATUSES), name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    rehearsal_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rehearsals.id", ondelete="CASCADE")
    )
    member_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("production_members.id", ondelete="RESTRICT")
    )
    status: Mapped[str] = mapped_column(default="not_called", server_default="not_called")
    check_in_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)


class Report(TimestampMixin, Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = uuid_pk()
    rehearsal_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rehearsals.id", ondelete="CASCADE")
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("production_members.id", ondelete="RESTRICT")
    )
    notes: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
