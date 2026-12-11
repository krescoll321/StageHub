import datetime as dt
import uuid
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal, get_args


from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, StringConstraints, model_validator
from fastapi_users.password import PasswordHelper
from sqlalchemy.exc import IntegrityError
from sqlalchemy import and_, delete, func, insert, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.auth import auth_backend, current_user, fastapi_users
from app.db.models import (
    Attendance,
    Casting,
    Character,
    Conflict,
    Production,
    ProductionMember,
    Rehearsal,
    RehearsalCall,
    RehearsalScene,
    RehearsalSlot,
    Report,
    Scene,
    SceneCharacter,
    User,
)
from app.db.services.membership import get_membership_async
from app.db.services.solver_io import read_constraints, write_schedule
from app.db.session import get_async_session
from app.solver.scheduler import ScheduleInfeasibleError, solve_schedule
from fastapi.responses import Response
from app.report_pdf import generate_report_pdf
import os

# Mirrors frontend/src/types/permissions.ts; change both together.
Permission = Literal[
    "dashboard.view",
    "schedule.view",
    "schedule.edit",
    "roster.view",
    "roster.edit",
    "attendance.view",
    "attendance.edit",
    "reports.view",
    "reports.create",
    "users.manage",
]
UserRole = Literal["Administrator", "Stage Manager", "Performer", "Designer"]
ALL_PERMISSIONS = list(get_args(Permission))
ROLE_PERMISSIONS = {
    "Administrator": ALL_PERMISSIONS,
    "Stage Manager": [
        "dashboard.view",
        "schedule.view",
        "schedule.edit",
        "roster.view",
        "attendance.view",
        "attendance.edit",
        "reports.view",
        "reports.create",
    ],
    "Performer": ["dashboard.view", "schedule.view", "roster.view"],
    "Designer": ["dashboard.view", "schedule.view", "roster.view", "reports.view"],
}
# production_members.role <-> the label the UI shows; crew also shows as Designer.
# Administrator is users.is_superuser, not a membership role.
LABEL_OF = {
    "stage_manager": "Stage Manager",
    "production_team": "Designer",
    "crew": "Designer",
    "cast": "Performer",
}
ROLE_OF = {"Stage Manager": "stage_manager", "Designer": "production_team", "Performer": "cast"}

NAME = func.coalesce(User.full_name, User.email)
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


# Field names are camelCase on purpose: this is the JSON the frontend types already expect.
class StageHubUser(BaseModel):
    id: str
    name: str
    email: str
    role: str
    permissions: list[str]


class UserPatch(BaseModel):
    role: UserRole | None = None
    permissions: list[Permission] | None = None

class PendingRegistration(BaseModel):
    id: str
    name: str
    email: str
    isVerified: bool
    createdAt: str


class RegistrationApproval(BaseModel):
    role: UserRole = "Performer"

class UserCreate(BaseModel):
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    email: EmailStr
    password: Annotated[
        str, StringConstraints(min_length=12, max_length=128)
    ]
    role: UserRole = "Performer"

class UserRegistration(BaseModel):
    name: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=100
        )
    ]

    email: EmailStr

    password: Annotated[
        str,
        StringConstraints(
            min_length=12,
            max_length=128
        )
    ]

class CastMember(BaseModel):
    character: str
    performer: str


class SceneOut(BaseModel):
    id: str
    sceneUuid: str
    act: int
    scene: str
    pageStart: int | None = None
    pageEnd: int | None = None
    estMinutes: int | None = None
    sortOrder: int = 1
    cast: list[CastMember]


class SceneIn(BaseModel):
    sceneLabel: Name
    title: str | None = None
    pageStart: int | None = None
    pageEnd: int | None = None
    estMinutes: int | None = None
    sortOrder: int | None = None

    @model_validator(mode="after")
    def _validate_scene(self):
        if self.pageStart is not None and self.pageStart < 1:
            raise ValueError("pageStart must be at least 1")
        if self.pageEnd is not None and self.pageEnd < 1:
            raise ValueError("pageEnd must be at least 1")
        if (
            self.pageStart is not None
            and self.pageEnd is not None
            and self.pageEnd < self.pageStart
        ):
            raise ValueError("pageEnd must be greater than or equal to pageStart")
        if self.estMinutes is not None and self.estMinutes <= 0:
            raise ValueError("estMinutes must be positive")
        return self


class ConflictOut(BaseModel):
    performer: str
    date: str
    startTime: str
    endTime: str


class ConflictDetailOut(BaseModel):
    id: str
    memberId: str
    performer: str
    date: str
    startTime: str
    endTime: str
    isHard: bool
    note: str | None = None


class ConflictIn(BaseModel):
    memberId: uuid.UUID | None = None
    date: dt.date
    startTime: dt.time
    endTime: dt.time
    isHard: bool = True
    note: str | None = None

    @model_validator(mode="after")
    def _end_after_start(self):
        if self.endTime <= self.startTime:
            raise ValueError("endTime must be after startTime")
        return self


class RehearsalSlotOut(BaseModel):
    id: str
    date: str
    startTime: str
    endTime: str
    room: str | None = None


class RehearsalSlotIn(BaseModel):
    date: dt.date
    startTime: dt.time
    endTime: dt.time
    room: str | None = None

    @model_validator(mode="after")
    def _end_after_start(self):
        if self.endTime <= self.startTime:
            raise ValueError("endTime must be after startTime")
        return self


class RosterMember(BaseModel):
    id: str
    memberId: uuid.UUID | None = None
    performer: Name
    character: Name
    sceneIds: list[str]


class RosterEligibleMember(BaseModel):
    id: str
    name: str


class RehearsalIn(BaseModel):
    id: uuid.UUID
    sceneId: str
    date: dt.date
    startTime: dt.time
    endTime: dt.time
    room: str | None = None

    @model_validator(mode="after")
    def _end_after_start(self):
        if self.endTime <= self.startTime:
            raise ValueError("endTime must be after startTime")
        return self


class ReportFields(BaseModel):
    staffPresent: str = ""
    calledToday: str = ""
    late: str = ""
    absent: str = ""
    injuries: str = ""
    illnesses: str = ""
    timekeeping: str = ""
    productionNotes: str = ""
    rehearsalNotes: str = ""


class ReportOut(ReportFields):
    id: str
    rehearsalId: str
    date: str
    author: str
    createdAt: str


class ReminderPreviewOut(BaseModel):
    memberId: str
    performer: str
    phoneStatus: Literal["ready", "missing_phone"]
    message: str
    sent: bool = False


class AttendanceUpdate(BaseModel):
    status: Literal["not_marked", "present", "late", "absent"]


class AttendanceOut(BaseModel):
    memberId: str
    performer: str
    character: str
    status: str
    messagingId: int | None = None


class RehearsalOut(BaseModel):
    id: str
    sceneId: str
    act: int
    scene: str
    date: str
    startTime: str
    endTime: str
    room: str | None = None
    origin: str = "manual"
    cast: list[CastMember]


def clean_optional(val: str | None) -> str | None:
    if val is None:
        return None
    stripped = val.strip()
    return stripped or None


class MessagingLinkIn(BaseModel):
    email: str
    messagingId: int


class MessagingLinkOut(BaseModel):
    email: str
    name: str
    messagingId: int


def hhmm(t: dt.time) -> str:
    return t.strftime("%H:%M")


def act_of(scene_label: str) -> int:
    head = scene_label.split(".")[0]
    # shortcut: labels are "<act>.<scene>"; anything else lands in act 1
    return int(head) if head.isdigit() else 1


def label_of(user: User, member: ProductionMember | None) -> str:
    return "Administrator" if user.is_superuser else LABEL_OF[member.role]


def permissions_of(user: User, member: ProductionMember | None) -> list[str]:
    if member is not None and member.permissions is not None:
        return list(member.permissions)
    return list(ROLE_PERMISSIONS[label_of(user, member)])


def to_user(user: User, member: ProductionMember | None) -> StageHubUser:
    return StageHubUser(
        id=str(user.id),
        name=user.full_name or user.email,
        email=user.email,
        role=label_of(user, member),
        permissions=permissions_of(user, member),
    )


@dataclass
class Ctx:
    session: AsyncSession
    user: User
    member: ProductionMember | None
    production_id: uuid.UUID
    permissions: list[str]


async def get_ctx(
    user: User = Depends(current_user), session: AsyncSession = Depends(get_async_session)
) -> Ctx:
    # shortcut: one show per account (first membership, or the first production for an
    # administrator); add a production picker once a second show exists
    production_id = await session.scalar(
        select(ProductionMember.production_id)
        .where(ProductionMember.user_id == user.id)
        .order_by(ProductionMember.created_at)
        .limit(1)
    )
    if production_id is None and user.is_superuser:
        production_id = await session.scalar(
            select(Production.id).order_by(Production.created_at).limit(1)
        )
    if production_id is None:
        raise HTTPException(403, "You are not a member of any production.")
    member = await get_membership_async(session, user.id, production_id)
    return Ctx(session, user, member, production_id, permissions_of(user, member))


def require(permission: Permission):
    async def check(ctx: Ctx = Depends(get_ctx)) -> Ctx:
        if permission not in ctx.permissions:
            raise HTTPException(403, "You don't have permission to do that.")
        return ctx

    return check


async def load_scenes(s: AsyncSession, pid: uuid.UUID) -> dict[uuid.UUID, SceneOut]:
    scenes = await s.scalars(
        select(Scene).where(Scene.production_id == pid).order_by(Scene.sort_order)
    )
    cast = defaultdict(list)
    rows = await s.execute(
        select(SceneCharacter.scene_id, Character.name, NAME)
        .select_from(SceneCharacter)
        .join(Character, Character.id == SceneCharacter.character_id)
        .join(Casting, Casting.character_id == Character.id)
        .join(ProductionMember, ProductionMember.id == Casting.member_id)
        .join(User, User.id == ProductionMember.user_id)
        .where(Character.production_id == pid)
        .order_by(Character.name)
    )
    for scene_id, character, performer in rows:
        cast[scene_id].append(CastMember(character=character, performer=performer))
    return {
        sc.id: SceneOut(
            id=sc.scene_label,
            sceneUuid=str(sc.id),
            act=act_of(sc.scene_label),
            scene=sc.title or sc.scene_label,
            pageStart=sc.page_start,
            pageEnd=sc.page_end,
            estMinutes=sc.est_minutes,
            sortOrder=sc.sort_order,
            cast=cast[sc.id],
        )
        for sc in scenes
    }


async def load_roster(s: AsyncSession, pid: uuid.UUID) -> list[RosterMember]:
    rows = await s.execute(
        select(Casting.id, ProductionMember.id, NAME, Character.id, Character.name)
        .select_from(Casting)
        .join(Character, Character.id == Casting.character_id)
        .join(ProductionMember, ProductionMember.id == Casting.member_id)
        .join(User, User.id == ProductionMember.user_id)
        .where(Character.production_id == pid)
        .order_by(NAME, Character.name)
    )
    labels = defaultdict(list)
    links = await s.execute(
        select(SceneCharacter.character_id, Scene.scene_label)
        .select_from(SceneCharacter)
        .join(Scene, Scene.id == SceneCharacter.scene_id)
        .where(Scene.production_id == pid)
        .order_by(Scene.sort_order)
    )
    for character_id, label in links:
        labels[character_id].append(label)
    # a character cast to two people shares one scene list, so editing it edits both rows
    return [
        RosterMember(
            id=str(casting_id),
            memberId=member_id,
            performer=who,
            character=name,
            sceneIds=labels[char_id],
        )
        for casting_id, member_id, who, char_id, name in rows
    ]


async def load_rehearsals(
    s: AsyncSession, pid: uuid.UUID, only: uuid.UUID | None = None
) -> list[RehearsalOut]:
    scenes = await load_scenes(s, pid)
    query = (
        select(Rehearsal, RehearsalScene.scene_id)
        .select_from(Rehearsal)
        .join(RehearsalScene, RehearsalScene.rehearsal_id == Rehearsal.id)
        .join(Scene, Scene.id == RehearsalScene.scene_id)
        .where(Rehearsal.production_id == pid)
        .order_by(Rehearsal.event_date, Rehearsal.start_time, Scene.sort_order)
    )
    if only is not None:
        query = query.where(Rehearsal.id == only)
    out: dict[uuid.UUID, RehearsalOut] = {}
    for r, scene_id in await s.execute(query):
        # the UI shows one scene per rehearsal; rehearsals with none are left out
        if r.id in out:
            continue
        sc = scenes[scene_id]
        out[r.id] = RehearsalOut(
            id=str(r.id),
            sceneId=sc.id,
            act=sc.act,
            scene=sc.scene,
            date=r.event_date.isoformat(),
            startTime=hhmm(r.start_time),
            endTime=hhmm(r.end_time),
            room=r.room,
            origin=r.origin,
            cast=sc.cast,
        )
    return list(out.values())


async def scene_uuid(s: AsyncSession, pid: uuid.UUID, label: str) -> uuid.UUID:
    scene_id = await s.scalar(
        select(Scene.id).where(Scene.production_id == pid, Scene.scene_label == label)
    )
    if scene_id is None:
        raise HTTPException(422, f"Unknown scene '{label}'.")
    return scene_id


async def production_users(s: AsyncSession, pid: uuid.UUID):
    rows = await s.execute(
        select(User, ProductionMember)
        .outerjoin(
            ProductionMember,
            and_(ProductionMember.user_id == User.id, ProductionMember.production_id == pid),
        )
        .where(or_(User.is_superuser, ProductionMember.id.is_not(None)))
        .order_by(User.created_at, User.email)
    )
    return rows.all()


api = APIRouter(prefix="/api")


@api.get("/health")
async def health():
    return {"status": "ok"}


@api.get("/me", response_model=StageHubUser)
async def me(ctx: Ctx = Depends(get_ctx)):
    return to_user(ctx.user, ctx.member)


@api.get("/scenes", response_model=list[SceneOut])
async def scenes(ctx: Ctx = Depends(require("schedule.view"))):
    return list((await load_scenes(ctx.session, ctx.production_id)).values())


async def _ensure_scene_unique(
    s: AsyncSession,
    pid: uuid.UUID,
    label: str,
    title: str | None,
    exclude_id: uuid.UUID | None = None,
) -> None:
    existing_scenes = list(
        await s.scalars(select(Scene).where(Scene.production_id == pid))
    )
    target_act = act_of(label)
    target_display = (title or label).lower()
    for sc in existing_scenes:
        if exclude_id is not None and sc.id == exclude_id:
            continue
        if sc.scene_label.lower() == label.lower():
            raise HTTPException(409, "A scene with that label already exists.")
        if act_of(sc.scene_label) == target_act and (sc.title or sc.scene_label).lower() == target_display:
            raise HTTPException(409, "Another scene in that act already uses that title.")


@api.post("/scenes", response_model=SceneOut, status_code=201)
async def create_scene(body: SceneIn, ctx: Ctx = Depends(require("schedule.edit"))):
    s, pid = ctx.session, ctx.production_id
    label = body.sceneLabel.strip()
    title = clean_optional(body.title)
    await _ensure_scene_unique(s, pid, label, title)

    if body.sortOrder is not None:
        sort_order = body.sortOrder
    else:
        max_order = await s.scalar(
            select(func.coalesce(func.max(Scene.sort_order), 0)).where(Scene.production_id == pid)
        )
        sort_order = (max_order or 0) + 1

    scene = Scene(
        id=uuid.uuid4(),
        production_id=pid,
        scene_label=label,
        title=title,
        page_start=body.pageStart,
        page_end=body.pageEnd,
        sort_order=sort_order,
        est_minutes=body.estMinutes,
    )
    s.add(scene)
    await s.commit()
    return (await load_scenes(s, pid))[scene.id]


@api.put("/scenes/{scene_uuid}", response_model=SceneOut)
async def update_scene(
    scene_uuid: uuid.UUID, body: SceneIn, ctx: Ctx = Depends(require("schedule.edit"))
):
    s, pid = ctx.session, ctx.production_id
    scene = await s.scalar(
        select(Scene).where(Scene.id == scene_uuid, Scene.production_id == pid)
    )
    if scene is None:
        raise HTTPException(404, "Scene not found.")

    label = body.sceneLabel.strip()
    title = clean_optional(body.title)
    await _ensure_scene_unique(s, pid, label, title, exclude_id=scene.id)

    scene.scene_label = label
    scene.title = title
    scene.page_start = body.pageStart
    scene.page_end = body.pageEnd
    scene.est_minutes = body.estMinutes
    if body.sortOrder is not None:
        scene.sort_order = body.sortOrder
    await s.commit()
    return (await load_scenes(s, pid))[scene.id]


@api.delete("/scenes/{scene_uuid}", status_code=204)
async def delete_scene(scene_uuid: uuid.UUID, ctx: Ctx = Depends(require("schedule.edit"))):
    s, pid = ctx.session, ctx.production_id
    scene = await s.scalar(
        select(Scene).where(Scene.id == scene_uuid, Scene.production_id == pid)
    )
    if scene is None:
        raise HTTPException(404, "Scene not found.")
    has_rehearsal = await s.scalar(
        select(RehearsalScene.rehearsal_id).where(RehearsalScene.scene_id == scene.id).limit(1)
    )
    if has_rehearsal is not None:
        raise HTTPException(
            409,
            "Cannot delete a scene that has scheduled rehearsals. Delete or reassign its rehearsals first.",
        )
    await s.delete(scene)
    await s.commit()


def conflict_to_detail(c: Conflict, performer_name: str) -> ConflictDetailOut:
    return ConflictDetailOut(
        id=str(c.id),
        memberId=str(c.member_id),
        performer=performer_name,
        date=c.conflict_date.isoformat(),
        startTime=hhmm(c.start_time),
        endTime=hhmm(c.end_time),
        isHard=c.is_hard,
        note=c.note,
    )


@api.get("/conflicts", response_model=list[ConflictOut])
async def conflicts(ctx: Ctx = Depends(require("schedule.view"))):
    # only hard conflicts: the UI treats every row here as "cannot schedule"
    rows = await ctx.session.execute(
        select(NAME, Conflict.conflict_date, Conflict.start_time, Conflict.end_time)
        .select_from(Conflict)
        .join(ProductionMember, ProductionMember.id == Conflict.member_id)
        .join(User, User.id == ProductionMember.user_id)
        .where(ProductionMember.production_id == ctx.production_id, Conflict.is_hard)
        .order_by(Conflict.conflict_date, Conflict.start_time)
    )
    return [
        ConflictOut(performer=who, date=d.isoformat(), startTime=hhmm(st), endTime=hhmm(et))
        for who, d, st, et in rows
    ]


@api.get("/conflicts/detail", response_model=list[ConflictDetailOut])
async def list_conflicts_detail(ctx: Ctx = Depends(require("schedule.view"))):
    query = (
        select(Conflict, NAME)
        .select_from(Conflict)
        .join(ProductionMember, ProductionMember.id == Conflict.member_id)
        .join(User, User.id == ProductionMember.user_id)
        .where(ProductionMember.production_id == ctx.production_id)
    )
    if "schedule.edit" not in ctx.permissions:
        if ctx.member is None:
            return []
        query = query.where(Conflict.member_id == ctx.member.id)
    rows = await ctx.session.execute(
        query.order_by(Conflict.conflict_date, Conflict.start_time, NAME)
    )
    return [conflict_to_detail(c, name) for c, name in rows.all()]


async def _member_name(s: AsyncSession, pid: uuid.UUID, member_id: uuid.UUID) -> str:
    name = await s.scalar(
        select(NAME)
        .select_from(ProductionMember)
        .join(User, User.id == ProductionMember.user_id)
        .where(ProductionMember.id == member_id, ProductionMember.production_id == pid)
    )
    if name is None:
        raise HTTPException(422, "Selected person is not a member of this production.")
    return name


@api.post("/conflicts", response_model=ConflictDetailOut, status_code=201)
async def create_conflict(body: ConflictIn, ctx: Ctx = Depends(require("schedule.view"))):
    s, pid = ctx.session, ctx.production_id
    if body.memberId is None or (ctx.member is not None and body.memberId == ctx.member.id):
        if ctx.member is None:
            raise HTTPException(422, "Select a production member for this conflict.")
        target_member_id = ctx.member.id
    else:
        if "schedule.edit" not in ctx.permissions:
            raise HTTPException(403, "You can only add conflicts for yourself.")
        target_member_id = body.memberId

    performer_name = await _member_name(s, pid, target_member_id)
    conflict = Conflict(
        id=uuid.uuid4(),
        member_id=target_member_id,
        conflict_date=body.date,
        start_time=body.startTime,
        end_time=body.endTime,
        is_hard=body.isHard,
        note=clean_optional(body.note),
    )
    s.add(conflict)
    await s.commit()
    return conflict_to_detail(conflict, performer_name)


@api.put("/conflicts/{conflict_id}", response_model=ConflictDetailOut)
async def update_conflict(
    conflict_id: uuid.UUID, body: ConflictIn, ctx: Ctx = Depends(require("schedule.view"))
):
    s, pid = ctx.session, ctx.production_id
    row = (
        await s.execute(
            select(Conflict, NAME)
            .join(ProductionMember, ProductionMember.id == Conflict.member_id)
            .join(User, User.id == ProductionMember.user_id)
            .where(Conflict.id == conflict_id, ProductionMember.production_id == pid)
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(404, "Conflict not found.")
    conflict, performer_name = row

    can_manage_all = "schedule.edit" in ctx.permissions
    if not can_manage_all and (ctx.member is None or conflict.member_id != ctx.member.id):
        raise HTTPException(403, "You can only edit your own conflicts.")

    if body.memberId is not None and body.memberId != conflict.member_id:
        if not can_manage_all:
            raise HTTPException(403, "You can only edit your own conflicts.")
        performer_name = await _member_name(s, pid, body.memberId)
        conflict.member_id = body.memberId

    conflict.conflict_date = body.date
    conflict.start_time = body.startTime
    conflict.end_time = body.endTime
    conflict.is_hard = body.isHard
    conflict.note = clean_optional(body.note)
    await s.commit()
    return conflict_to_detail(conflict, performer_name)


@api.delete("/conflicts/{conflict_id}", status_code=204)
async def delete_conflict(conflict_id: uuid.UUID, ctx: Ctx = Depends(require("schedule.view"))):
    s, pid = ctx.session, ctx.production_id
    conflict = await s.scalar(
        select(Conflict)
        .join(ProductionMember, ProductionMember.id == Conflict.member_id)
        .where(Conflict.id == conflict_id, ProductionMember.production_id == pid)
    )
    if conflict is None:
        raise HTTPException(404, "Conflict not found.")
    if "schedule.edit" not in ctx.permissions and (
        ctx.member is None or conflict.member_id != ctx.member.id
    ):
        raise HTTPException(403, "You can only delete your own conflicts.")
    await s.delete(conflict)
    await s.commit()


def slot_to_out(slot: RehearsalSlot) -> RehearsalSlotOut:
    return RehearsalSlotOut(
        id=str(slot.id),
        date=slot.slot_date.isoformat(),
        startTime=hhmm(slot.start_time),
        endTime=hhmm(slot.end_time),
        room=slot.room,
    )


async def _slot_clash_exists(
    s: AsyncSession,
    pid: uuid.UUID,
    slot_date: dt.date,
    start_time: dt.time,
    end_time: dt.time,
    room: str | None,
    exclude_id: uuid.UUID | None = None,
) -> bool:
    existing = await s.scalars(
        select(RehearsalSlot).where(
            RehearsalSlot.production_id == pid,
            RehearsalSlot.slot_date == slot_date,
            RehearsalSlot.start_time == start_time,
            RehearsalSlot.end_time == end_time,
        )
    )
    wanted_room = (room or "").strip().casefold()
    for row in existing:
        if exclude_id is not None and row.id == exclude_id:
            continue
        if (row.room or "").strip().casefold() == wanted_room:
            return True
    return False


@api.get("/slots", response_model=list[RehearsalSlotOut])
async def list_slots(ctx: Ctx = Depends(require("schedule.view"))):
    rows = await ctx.session.scalars(
        select(RehearsalSlot)
        .where(RehearsalSlot.production_id == ctx.production_id)
        .order_by(RehearsalSlot.slot_date, RehearsalSlot.start_time, RehearsalSlot.room)
    )
    return [slot_to_out(slot) for slot in rows]


@api.post("/slots", response_model=RehearsalSlotOut, status_code=201)
async def create_slot(body: RehearsalSlotIn, ctx: Ctx = Depends(require("schedule.edit"))):
    s, pid = ctx.session, ctx.production_id
    room = clean_optional(body.room)
    if await _slot_clash_exists(s, pid, body.date, body.startTime, body.endTime, room):
        raise HTTPException(409, "That rehearsal slot already exists.")
    slot = RehearsalSlot(
        id=uuid.uuid4(),
        production_id=pid,
        slot_date=body.date,
        start_time=body.startTime,
        end_time=body.endTime,
        room=room,
    )
    s.add(slot)
    await s.commit()
    return slot_to_out(slot)


@api.put("/slots/{slot_id}", response_model=RehearsalSlotOut)
async def update_slot(
    slot_id: uuid.UUID, body: RehearsalSlotIn, ctx: Ctx = Depends(require("schedule.edit"))
):
    s, pid = ctx.session, ctx.production_id
    slot = await s.scalar(
        select(RehearsalSlot).where(
            RehearsalSlot.id == slot_id, RehearsalSlot.production_id == pid
        )
    )
    if slot is None:
        raise HTTPException(404, "Rehearsal slot not found.")
    room = clean_optional(body.room)
    if await _slot_clash_exists(
        s, pid, body.date, body.startTime, body.endTime, room, exclude_id=slot.id
    ):
        raise HTTPException(409, "That rehearsal slot already exists.")
    slot.slot_date = body.date
    slot.start_time = body.startTime
    slot.end_time = body.endTime
    slot.room = room
    await s.commit()
    return slot_to_out(slot)


@api.delete("/slots/{slot_id}", status_code=204)
async def delete_slot(slot_id: uuid.UUID, ctx: Ctx = Depends(require("schedule.edit"))):
    s, pid = ctx.session, ctx.production_id
    slot = await s.scalar(
        select(RehearsalSlot).where(
            RehearsalSlot.id == slot_id, RehearsalSlot.production_id == pid
        )
    )
    if slot is None:
        raise HTTPException(404, "Rehearsal slot not found.")
    await s.delete(slot)
    await s.commit()


@api.get("/roster/members", response_model=list[RosterEligibleMember])
async def get_roster_members(
    ctx: Ctx = Depends(get_ctx)
):
    if "roster.edit" not in ctx.permissions and "schedule.edit" not in ctx.permissions:
        raise HTTPException(403, "You don't have permission to do that.")

    s, pid = ctx.session, ctx.production_id

    rows = await s.execute(
        select(ProductionMember.id, NAME)
        .select_from(ProductionMember)
        .join(User, User.id == ProductionMember.user_id)
        .where(
            ProductionMember.production_id == pid,
            User.is_active.is_(True)
        )
        .order_by(NAME)
    )

    return [
        RosterEligibleMember(id=str(member_id), name=name)
        for member_id, name in rows
    ]

@api.get("/roster", response_model=list[RosterMember])
async def get_roster(ctx: Ctx = Depends(require("roster.view"))):
    return await load_roster(ctx.session, ctx.production_id)


@api.put("/roster", response_model=list[RosterMember])
async def put_roster(body: list[RosterMember], ctx: Ctx = Depends(require("roster.edit"))):
    """Replace the production's roster with `body` in one transaction."""
    s, pid = ctx.session, ctx.production_id
    member_rows = await s.execute(
        select(ProductionMember.id, NAME)
        .select_from(ProductionMember)
        .join(User, User.id == ProductionMember.user_id)
        .where(ProductionMember.production_id == pid)
    )
    # members can share a name, so keep every id per name and each member's own name
    names: dict[uuid.UUID, str] = {}
    by_name: dict[str, list[uuid.UUID]] = defaultdict(list)
    for member_id, name in member_rows:
        names[member_id] = name.lower()
        by_name[name.lower()].append(member_id)
    scene_rows = await s.execute(
        select(Scene.id, Scene.scene_label).where(Scene.production_id == pid)
    )
    scenes = {label: scene_id for scene_id, label in scene_rows}
    characters = {
        c.name.lower(): c
        for c in await s.scalars(select(Character).where(Character.production_id == pid))
    }
    existing = {
        str(c.id): c
        for c in await s.scalars(
            select(Casting)
            .join(Character, Character.id == Casting.character_id)
            .where(Character.production_id == pid)
        )
    }

    # deletes go first so a removed row can be re-added without tripping the unique constraint
    keep = {r.id for r in body}
    if len(keep) != len(body):
        raise HTTPException(422, "Duplicate casting IDs in roster.")
    for casting_id, casting in existing.items():
        if casting_id not in keep:
            await s.delete(casting)
    await s.flush()

    pairs: set[tuple[uuid.UUID, uuid.UUID]] = set()
    character_scenes: dict[uuid.UUID, set[uuid.UUID]] = {}
    for r in body:
        casting = existing.get(r.id)
        wanted = r.performer.lower()
        if r.memberId is not None and r.memberId not in names:
            raise HTTPException(422, "Selected performer is not a member of this production.")
        if r.memberId is not None and names.get(r.memberId) == wanted:
            member_id = r.memberId
        elif r.memberId is None and casting is not None and names.get(casting.member_id) == wanted:
            # name unchanged: keep this person even if another member has the same name
            member_id = casting.member_id
        else:
            matches = by_name.get(wanted, [])
            if not matches:
                raise HTTPException(422, f"'{r.performer}' is not a member of this production.")
            if len(matches) > 1:
                raise HTTPException(
                    422, f"More than one member is named '{r.performer}'. Rename one of them first."
                )
            member_id = matches[0]
        unknown = [label for label in r.sceneIds if label not in scenes]
        if unknown:
            raise HTTPException(422, f"Unknown scene '{unknown[0]}'.")
        character = characters.get(r.character.lower())
        if character is None:
            character = Character(id=uuid.uuid4(), production_id=pid, name=r.character)
            s.add(character)
            # Insert the character before creating a casting that references it.
            await s.flush()
            characters[r.character.lower()] = character
        if (member_id, character.id) in pairs:
            raise HTTPException(422, f"{r.performer} is listed twice as {r.character}.")
        pairs.add((member_id, character.id))
        if casting is None:
            s.add(Casting(id=uuid.uuid4(), member_id=member_id, character_id=character.id))
        else:
            casting.member_id, casting.character_id = member_id, character.id
        character_scenes[character.id] = {scenes[label] for label in r.sceneIds}

    await s.flush()
    if character_scenes:
        await s.execute(
            delete(SceneCharacter).where(SceneCharacter.character_id.in_(list(character_scenes)))
        )
        links = [
            {"scene_id": scene_id, "character_id": character_id}
            for character_id, scene_ids in character_scenes.items()
            for scene_id in scene_ids
        ]
        if links:
            await s.execute(insert(SceneCharacter), links)
    cast_char_ids = (
        select(Casting.character_id)
        .join(Character, Character.id == Casting.character_id)
        .where(Character.production_id == pid)
    )
    await s.execute(
        delete(Character).where(
            Character.production_id == pid,
            Character.id.not_in(cast_char_ids),
        )
    )
    await s.commit()
    return await load_roster(s, pid)


@api.get("/rehearsals", response_model=list[RehearsalOut])
async def get_rehearsals(ctx: Ctx = Depends(require("schedule.view"))):
    return await load_rehearsals(ctx.session, ctx.production_id)


async def sync_rehearsal_calls(
    s: AsyncSession, rehearsal_id: uuid.UUID, scene_id: uuid.UUID, call_time: dt.time
) -> None:
    member_ids = list(
        await s.scalars(
            select(Casting.member_id)
            .join(SceneCharacter, SceneCharacter.character_id == Casting.character_id)
            .where(SceneCharacter.scene_id == scene_id)
            .distinct()
        )
    )
    await s.execute(delete(RehearsalCall).where(RehearsalCall.rehearsal_id == rehearsal_id))
    for member_id in member_ids:
        s.add(
            RehearsalCall(
                id=uuid.uuid4(),
                rehearsal_id=rehearsal_id,
                member_id=member_id,
                call_time=call_time,
            )
        )

@api.post("/auth/register", status_code=201)
async def register_user(
    body: UserRegistration,
    session: AsyncSession = Depends(get_async_session)
):
    if os.getenv("ALLOW_PUBLIC_REGISTRATION", "false").strip().lower() != "true":
        raise HTTPException(
            403,
            "Public registration is currently unavailable. Please contact your administrator."
        )
    email = str(body.email).strip().lower()
    domain = email.rsplit("@", 1)[-1]

    if domain not in {"gmail.com", "isu.edu"}:
        raise HTTPException(
            422,
            "Please register using a Gmail or ISU email address."
        )

    existing = await session.scalar(
        select(User.id).where(
            func.lower(User.email) == email
        )
    )

    if existing is not None:
        raise HTTPException(
            409,
            "An account with this email already exists."
        )

    user = User(
        id=uuid.uuid4(),
        email=email,
        full_name=body.name,
        hashed_password=PasswordHelper().hash(body.password),
        is_active=False,
        is_verified=False,
        is_superuser=False,
        account_status="pending"
    )

    session.add(user)

    try:
        await session.commit()

    except IntegrityError as exc:
        await session.rollback()

        raise HTTPException(
            409,
            "The account could not be registered."
        ) from exc

    return {
        "message": "Registration submitted successfully.",
        "account_status": "pending"
    }

@api.post("/rehearsals", response_model=RehearsalOut, status_code=201)
async def create_rehearsal(body: RehearsalIn, ctx: Ctx = Depends(require("schedule.edit"))):
    s, pid = ctx.session, ctx.production_id
    scene_id = await scene_uuid(s, pid, body.sceneId)
    if await s.get(Rehearsal, body.id) is not None:
        raise HTTPException(409, "That rehearsal already exists.")
    s.add(
        Rehearsal(
            id=body.id,
            production_id=pid,
            event_date=body.date,
            start_time=body.startTime,
            end_time=body.endTime,
            room=clean_optional(body.room),
            origin="manual",
        )
    )
    s.add(RehearsalScene(rehearsal_id=body.id, scene_id=scene_id))
    await s.flush()
    await sync_rehearsal_calls(s, body.id, scene_id, body.startTime)
    await s.commit()
    return (await load_rehearsals(s, pid, body.id))[0]


async def get_rehearsal(s: AsyncSession, pid: uuid.UUID, rehearsal_id: uuid.UUID) -> Rehearsal:
    rehearsal = await s.scalar(
        select(Rehearsal).where(Rehearsal.id == rehearsal_id, Rehearsal.production_id == pid)
    )
    if rehearsal is None:
        raise HTTPException(404, "Rehearsal not found.")
    return rehearsal


@api.put("/rehearsals/{rehearsal_id}", response_model=RehearsalOut)
async def update_rehearsal(
    rehearsal_id: uuid.UUID, body: RehearsalIn, ctx: Ctx = Depends(require("schedule.edit"))
):
    s, pid = ctx.session, ctx.production_id
    if body.id != rehearsal_id:
        raise HTTPException(422, "The id in the body must match the URL.")
    rehearsal = await get_rehearsal(s, pid, rehearsal_id)
    scene_id = await scene_uuid(s, pid, body.sceneId)
    rehearsal.event_date = body.date
    rehearsal.start_time = body.startTime
    rehearsal.end_time = body.endTime
    if "room" in body.model_fields_set:
        rehearsal.room = clean_optional(body.room)
    await s.execute(delete(RehearsalScene).where(RehearsalScene.rehearsal_id == rehearsal_id))
    s.add(RehearsalScene(rehearsal_id=rehearsal_id, scene_id=scene_id))
    await s.flush()
    await sync_rehearsal_calls(s, rehearsal_id, scene_id, body.startTime)
    await s.commit()
    return (await load_rehearsals(s, pid, rehearsal_id))[0]


@api.delete("/rehearsals/{rehearsal_id}", status_code=204)
async def delete_rehearsal(rehearsal_id: uuid.UUID, ctx: Ctx = Depends(require("schedule.edit"))):
    # the database cascades to this rehearsal's calls, attendance and reports
    await ctx.session.delete(await get_rehearsal(ctx.session, ctx.production_id, rehearsal_id))
    await ctx.session.commit()



async def rehearsal_attendance_cast(
    s: AsyncSession, pid: uuid.UUID, rehearsal_id: uuid.UUID
) -> list[tuple[uuid.UUID, str, str]]:
    await get_rehearsal(s, pid, rehearsal_id)

    rows = await s.execute(
        select(ProductionMember.id, NAME, Character.name)
        .select_from(RehearsalScene)
        .join(
            SceneCharacter,
            SceneCharacter.scene_id == RehearsalScene.scene_id,
        )
        .join(
            Character,
            Character.id == SceneCharacter.character_id,
        )
        .join(
            Casting,
            Casting.character_id == Character.id,
        )
        .join(
            ProductionMember,
            ProductionMember.id == Casting.member_id,
        )
        .join(
            User,
            User.id == ProductionMember.user_id,
        )
        .where(
            RehearsalScene.rehearsal_id == rehearsal_id,
            ProductionMember.production_id == pid,
        )
        .order_by(NAME, Character.name)
        .distinct()
    )

    performers: dict[uuid.UUID, tuple[str, list[str]]] = {}

    for member_id, name, character in rows.all():
        if member_id not in performers:
            performers[member_id] = (name, [])

        characters = performers[member_id][1]

        if character not in characters:
            characters.append(character)

    return [
        (member_id, name, ", ".join(characters))
        for member_id, (name, characters) in performers.items()
    ]

@api.get(
    "/rehearsals/{rehearsal_id}/attendance",
    response_model=list[AttendanceOut],
)
async def get_attendance(
    rehearsal_id: uuid.UUID,
    ctx: Ctx = Depends(require("attendance.view")),
):
    s, pid = ctx.session, ctx.production_id
    cast = await rehearsal_attendance_cast(s, pid, rehearsal_id)
    rows = await s.execute(
        select(Attendance.member_id, Attendance.status).where(
            Attendance.rehearsal_id == rehearsal_id
        )
    )
    statuses = dict(rows.all())
    msg_rows = await s.execute(
        select(ProductionMember.id, User.messaging_id)
        .join(User, User.id == ProductionMember.user_id)
        .where(ProductionMember.production_id == pid)
    )
    messaging_ids = dict(msg_rows.all())
    return [
        AttendanceOut(
            memberId=str(member_id),
            performer=name,
            character=character,
            status=statuses.get(member_id, "not_marked"),
            messagingId=messaging_ids.get(member_id),
        )
        for member_id, name, character in cast
    ]


@api.put("/rehearsals/{rehearsal_id}/attendance/{member_id}")
async def set_attendance(
    rehearsal_id: uuid.UUID,
    member_id: uuid.UUID,
    body: AttendanceUpdate,
    ctx: Ctx = Depends(require("attendance.edit")),
):
    s, pid = ctx.session, ctx.production_id
    cast = await rehearsal_attendance_cast(s, pid, rehearsal_id)
    if member_id not in {member for member, _, _ in cast}:
        raise HTTPException(404, "Performer is not cast in this rehearsal.")

    existing = await s.scalar(
        select(Attendance).where(
            Attendance.rehearsal_id == rehearsal_id,
            Attendance.member_id == member_id,
        )
    )
    if body.status == "not_marked":
        if existing is not None:
            await s.delete(existing)
    elif body.status in ("present", "late"):
        now_utc = dt.datetime.now(dt.timezone.utc)
        if existing is not None:
            existing.status = body.status
            if existing.check_in_time is None:
                existing.check_in_time = now_utc
        else:
            s.add(
                Attendance(
                    id=uuid.uuid4(),
                    rehearsal_id=rehearsal_id,
                    member_id=member_id,
                    status=body.status,
                    check_in_time=now_utc,
                )
            )
    elif existing is not None:
        existing.status = body.status
        existing.check_in_time = None
    else:
        s.add(
            Attendance(
                id=uuid.uuid4(),
                rehearsal_id=rehearsal_id,
                member_id=member_id,
                status=body.status,
                check_in_time=None,
            )
        )
    await s.commit()
    return {"memberId": str(member_id), "status": body.status}


def report_to_out(report: Report, rehearsal: Rehearsal, author: str) -> ReportOut:
    try:
        fields = ReportFields.model_validate_json(report.notes or "{}")
    except (ValueError, TypeError):
        # Older free-text reports are still readable.
        fields = ReportFields(rehearsalNotes=report.notes or "")
    return ReportOut(
        id=str(report.id),
        rehearsalId=str(report.rehearsal_id),
        date=rehearsal.event_date.isoformat(),
        author=author,
        createdAt=report.created_at.isoformat() if report.created_at else "",
        **fields.model_dump(),
    )


@api.get(
    "/rehearsals/{rehearsal_id}/reminders/preview",
    response_model=list[ReminderPreviewOut],
)
async def preview_rehearsal_reminders(
    rehearsal_id: uuid.UUID,
    ctx: Ctx = Depends(require("schedule.edit")),
):
    """Preview SMS copy for called performers. Does not contact Twilio or send."""
    s, pid = ctx.session, ctx.production_id
    rehearsal = await get_rehearsal(s, pid, rehearsal_id)
    rows = await s.execute(
        select(ProductionMember.id, NAME, User.phone, RehearsalCall.call_time)
        .select_from(RehearsalCall)
        .join(ProductionMember, ProductionMember.id == RehearsalCall.member_id)
        .join(User, User.id == ProductionMember.user_id)
        .where(
            RehearsalCall.rehearsal_id == rehearsal_id,
            ProductionMember.production_id == pid,
        )
        .order_by(NAME)
    )
    out = []
    for member_id, name, phone, call_time in rows.all():
        room = f" in {rehearsal.room}" if rehearsal.room else ""
        message = (
            f"StageHub rehearsal reminder for {name}: "
            f"{rehearsal.event_date.isoformat()} at {hhmm(call_time)}{room}. "
            "Please arrive on time."
        )
        out.append(
            ReminderPreviewOut(
                memberId=str(member_id),
                performer=name,
                phoneStatus="ready" if phone and phone.strip() else "missing_phone",
                message=message,
            )
        )
    return out


@api.get("/reports", response_model=list[ReportOut])
async def list_reports(ctx: Ctx = Depends(require("reports.view"))):
    rows = await ctx.session.execute(
        select(Report, Rehearsal, NAME)
        .join(Rehearsal, Rehearsal.id == Report.rehearsal_id)
        .join(ProductionMember, ProductionMember.id == Report.author_id)
        .join(User, User.id == ProductionMember.user_id)
        .where(Rehearsal.production_id == ctx.production_id)
        .order_by(Report.created_at.desc(), Report.id.desc())
    )
    return [report_to_out(r, rehearsal, name) for r, rehearsal, name in rows.all()]



@api.get("/reports/{report_id}/pdf")
async def download_report_pdf(
    report_id: uuid.UUID,
    ctx: Ctx = Depends(require("reports.view")),
):
    result = await ctx.session.execute(
        select(Report, Rehearsal, NAME)
        .join(
            Rehearsal,
            Rehearsal.id == Report.rehearsal_id,
        )
        .join(
            ProductionMember,
            ProductionMember.id == Report.author_id,
        )
        .join(
            User,
            User.id == ProductionMember.user_id,
        )
        .where(
            Report.id == report_id,
            Rehearsal.production_id == ctx.production_id,
        )
    )

    row = result.one_or_none()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    report, rehearsal, author = row

    report_data = report_to_out(
        report,
        rehearsal,
        author,
    ).model_dump()

    pdf = await run_in_threadpool(
        generate_report_pdf,
        report_data,
    )

    filename = (
        f"StageHub-Rehearsal-Report-"
        f"{report_data['date']}-"
        f"{str(report_id)[:8]}.pdf"
    )

    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            ),
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@api.post("/rehearsals/{rehearsal_id}/reports", response_model=ReportOut, status_code=201)
async def create_report(
    rehearsal_id: uuid.UUID,
    body: ReportFields,
    ctx: Ctx = Depends(require("reports.create")),
):
    rehearsal = await get_rehearsal(ctx.session, ctx.production_id, rehearsal_id)
    member = ctx.member
    if member is None:
        if not ctx.user.is_superuser:
            raise HTTPException(403, "A production membership is required to author a report.")
        member = ProductionMember(
            id=uuid.uuid4(),
            user_id=ctx.user.id,
            production_id=ctx.production_id,
            role="stage_manager",
        )
        ctx.session.add(member)
        await ctx.session.flush()
    report = Report(
        id=uuid.uuid4(),
        rehearsal_id=rehearsal.id,
        author_id=member.id,
        notes=body.model_dump_json(),
    )
    ctx.session.add(report)
    await ctx.session.commit()
    await ctx.session.refresh(report)
    return report_to_out(report, rehearsal, ctx.user.full_name or ctx.user.email)

@api.get("/users/pending", response_model=list[PendingRegistration])
async def get_pending_registrations(
    ctx: Ctx = Depends(require("users.manage"))
):
    if not ctx.user.is_superuser:
        raise HTTPException(
            403, "Only administrators can review registrations."
        )

    users = await ctx.session.scalars(
        select(User)
        .where(
            User.account_status == "pending",
            User.is_active.is_(False),
            User.is_superuser.is_(False)
        )
        .order_by(User.created_at)
    )

    return [
        PendingRegistration(
            id=str(user.id),
            name=user.full_name or user.email,
            email=user.email,
            isVerified=user.is_verified,
            createdAt=user.created_at.isoformat()
        )
        for user in users
    ]

@api.post(
    "/users/{user_id}/approve",
    response_model=StageHubUser
)
async def approve_registration(
    user_id: uuid.UUID,
    body: RegistrationApproval,
    ctx: Ctx = Depends(require("users.manage"))
):
    if not ctx.user.is_superuser:
        raise HTTPException(
            403, "Only administrators can approve registrations."
        )

    if body.role not in ROLE_OF:
        raise HTTPException(
            422, "Select a valid non-administrator role."
        )

    s, pid = ctx.session, ctx.production_id

    user = await s.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
    )

    if user is None:
        raise HTTPException(404, "Registration not found.")

    if (
        user.account_status != "pending"
        or user.is_active
        or user.is_superuser
    ):
        raise HTTPException(
            409, "This account is not pending approval."
        )

    existing_member = await s.scalar(
        select(ProductionMember.id)
        .where(ProductionMember.user_id == user.id)
    )

    if existing_member is not None:
        raise HTTPException(
            409, "This account already has a production membership."
        )

    member = ProductionMember(
        id=uuid.uuid4(),
        user_id=user.id,
        production_id=pid,
        role=ROLE_OF[body.role]
    )

    s.add(member)

    user.is_active = True
    user.account_status = "active"

    try:
        await s.commit()
    except IntegrityError as exc:
        await s.rollback()
        raise HTTPException(
            409, "The registration could not be approved."
        ) from exc

    return to_user(user, member)


@api.post("/users/{user_id}/reject")
async def reject_registration(
    user_id: uuid.UUID,
    ctx: Ctx = Depends(require("users.manage")),
):
    if not ctx.user.is_superuser:
        raise HTTPException(403, "Only administrators can reject registrations.")

    s = ctx.session
    user = await s.scalar(
        select(User).where(User.id == user_id).with_for_update()
    )

    if user is None:
        raise HTTPException(404, "Registration not found.")

    if user.account_status != "pending" or user.is_active or user.is_superuser:
        raise HTTPException(409, "This account is not pending approval.")

    user.is_active = False
    user.account_status = "removed"
    await s.commit()

    return {
        "message": "Registration rejected successfully.",
        "account_status": "removed",
    }


@api.get("/users", response_model=list[StageHubUser])
async def get_users(ctx: Ctx = Depends(require("users.manage"))):
    return [
        to_user(u, m)
        for u, m in await production_users(
            ctx.session, ctx.production_id
        )
        if u.is_active
    ]

@api.post("/users", response_model=StageHubUser, status_code=201)
async def create_user(
    body: UserCreate,
    ctx: Ctx = Depends(require("users.manage")),
):
    if not ctx.user.is_superuser:
        raise HTTPException(
            403, "Only administrators can create accounts."
        )

    s, pid = ctx.session, ctx.production_id
    email = str(body.email).strip().lower()

    existing = await s.scalar(
        select(User.id).where(func.lower(User.email) == email)
    )

    if existing is not None:
        raise HTTPException(
            409, "An account with this email already exists."
        )

    user = User(
        id=uuid.uuid4(),
        email=email,
        full_name=body.name,
        hashed_password=PasswordHelper().hash(body.password),
        is_active=True,
        is_verified=False,
        is_superuser=body.role == "Administrator",
    )

    s.add(user)
    member = None

    try:
        await s.flush()

        if body.role != "Administrator":
            member = ProductionMember(
                id=uuid.uuid4(),
                user_id=user.id,
                production_id=pid,
                role=ROLE_OF[body.role],
            )

            s.add(member)

        await s.commit()

    except IntegrityError as exc:
        await s.rollback()
        raise HTTPException(
            409, "The account could not be created due to a database conflict."
        ) from exc

    return to_user(user, member)

@api.delete("/users/{user_id}", status_code=204)
async def remove_user(
    user_id: uuid.UUID,
    ctx: Ctx = Depends(require("users.manage"))
):
    if not ctx.user.is_superuser:
        raise HTTPException(
            403, "Only administrators can remove users."
        )

    if user_id == ctx.user.id:
        raise HTTPException(
            400, "You cannot remove your own account."
        )

    s, pid = ctx.session, ctx.production_id
    rows = await production_users(s, pid)

    found = next(
        ((u, m) for u, m in rows if u.id == user_id),
        None
    )

    if found is None:
        raise HTTPException(404, "User not found.")

    user, member = found

    if user.is_superuser:
        others = [
            u for u, m in rows
            if u.is_superuser
            and u.is_active
            and u.id != user.id
            and "users.manage" in permissions_of(u, m)
        ]

        if not others:
            raise HTTPException(
                409, "The last administrator cannot be removed."
            )

    user.is_active = False
    user.account_status = "removed"
    await s.commit()

@api.patch("/users/{user_id}", response_model=StageHubUser)
async def patch_user(
    user_id: uuid.UUID, body: UserPatch, ctx: Ctx = Depends(require("users.manage"))
):
    s, pid = ctx.session, ctx.production_id
    rows = await production_users(s, pid)
    found = next(((u, m) for u, m in rows if u.id == user_id), None)
    if found is None:
        raise HTTPException(404, "User not found.")
    user, member = found

    before = label_of(user, member)
    target = body.role or before
    # is_superuser is global, so only an administrator may grant it or touch someone who has it
    if (target == "Administrator" or user.is_superuser) and not ctx.user.is_superuser:
        raise HTTPException(403, "Only administrators can change an administrator.")
    if body.permissions is not None:
        permissions = body.permissions
    elif target == before:
        permissions = permissions_of(user, member)
    else:
        permissions = ROLE_PERMISSIONS[target]

    if not ctx.user.is_superuser:
        if not set(permissions).issubset(set(ctx.permissions)):
            raise HTTPException(
                403,
                "You cannot grant permissions you do not have."
            )
    # never leave the show without an administrator who can manage users
    manages_now = user.is_superuser and "users.manage" in permissions_of(user, member)
    manages_after = target == "Administrator" and "users.manage" in permissions
    if manages_now and not manages_after:
        others = [
            u for u, m in rows
            if u.is_superuser and u.is_active and u.id != user.id
            and "users.manage" in permissions_of(u, m)
        ]
        if not others:
            raise HTTPException(409, "At least one administrator must keep user management access.")

    user.is_superuser = target == "Administrator"
    override = None if set(permissions) == set(ROLE_PERMISSIONS[target]) else list(permissions)
    if member is None and (target != "Administrator" or override is not None):
        member = ProductionMember(
            id=uuid.uuid4(), user_id=user.id, production_id=pid, role=ROLE_OF.get(target, "stage_manager")
        )
        s.add(member)
    if member is not None:
        # only rewrite the stored role when the label really changes, so crew stays crew
        if target != "Administrator" and LABEL_OF[member.role] != target:
            member.role = ROLE_OF[target]
        member.permissions = override
    await s.commit()
    return to_user(user, member)


@api.post("/schedule/generate")
async def generate_schedule(ctx: Ctx = Depends(require("schedule.edit"))):
    """Generate a schedule for an empty production, then save it in one transaction."""
    session, production_id = ctx.session, ctx.production_id

    # Protect manual rehearsals, attendance, and reports from regeneration.
    existing = await session.scalar(
        select(Rehearsal.id)
        .where(Rehearsal.production_id == production_id)
        .limit(1)
    )
    if existing is not None:
        raise HTTPException(
            409,
            "This production already has rehearsals. Use an empty test production.",
        )

    data = await session.run_sync(
        lambda sync_session: read_constraints(sync_session, production_id)
    )
    if not data["scenes"]:
        raise HTTPException(422, "No scenes are available to schedule.")
    if not data["time_slots"]:
        raise HTTPException(422, "No rehearsal slots are available.")

    # CP-SAT is synchronous; run it outside the async event loop.
    try:
        try:
            assignments = await run_in_threadpool(solve_schedule, data)
        except ScheduleInfeasibleError:
            # Preserve all essential constraints, scheduling as many scenes
            # as possible when a complete schedule does not fit.
            assignments = await run_in_threadpool(solve_schedule, data, best_effort=True)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except ScheduleInfeasibleError as exc:
        raise HTTPException(409, str(exc)) from exc

    if not assignments:
        raise HTTPException(409, "No scenes could be scheduled without violating hard constraints.")
    unscheduled = [scene for scene in data["scenes"] if scene not in {a.scene for a in assignments}]

    try:
        await session.run_sync(
            lambda sync_session: write_schedule(
                sync_session, production_id, assignments
            )
        )
        await session.commit()
    except Exception:
        await session.rollback()
        raise

    return {
        "message": "Partial schedule generated" if unscheduled else "Schedule generated successfully",
        "partial": bool(unscheduled),
        "unscheduled_scenes": unscheduled,
        "production_id": str(production_id),
        "assignments": [
            {"scene": assignment.scene, "slot": assignment.slot}
            for assignment in assignments
        ],
    }

# Link a user to a messaging ID 
@api.post("/messaging/link", response_model=MessagingLinkOut)
async def link_messaging(
    body: MessagingLinkIn, ctx: Ctx = Depends(require("attendance.edit"))
):
    s, pid = ctx.session, ctx.production_id
    wanted = body.email.strip().lower()
    rows = await production_users(s, pid)
    user = next((u for u, _ in rows if u.email.lower() == wanted), None)
    if user is None:
        raise HTTPException(404, f"No user found with email '{body.email}'.")

    # If this messaging_id was previously linked to another account, unlink it first
    previous = await s.scalar(
        select(User).where(User.messaging_id == body.messagingId, User.id != user.id)
    )
    if previous is not None:
        previous.messaging_id = None
        await s.flush()

    user.messaging_id = body.messagingId
    await s.commit()
    return MessagingLinkOut(
        email=user.email,
        name=user.full_name or user.email,
        messagingId=user.messaging_id,
    )


@api.get("/messaging/user/{messaging_id}", response_model=StageHubUser)
async def get_user_by_messaging_id(
    messaging_id: int, ctx: Ctx = Depends(require("attendance.view"))
):
    rows = await production_users(ctx.session, ctx.production_id)
    found = next(((u, m) for u, m in rows if u.messaging_id == messaging_id), None)
    if found is None:
        raise HTTPException(404, "No StageHub account is linked to this messaging ID.")
    user, member = found
    return to_user(user, member)


@api.delete("/schedule/solver")
async def clear_solver_schedule(ctx: Ctx = Depends(require("schedule.edit"))):
    """Delete solver-generated rehearsals that do not have attendance or reports."""
    s, pid = ctx.session, ctx.production_id
    solver_ids = set(
        await s.scalars(
            select(Rehearsal.id).where(
                Rehearsal.production_id == pid,
                Rehearsal.origin == "solver",
            )
        )
    )
    if not solver_ids:
        return {"deleted": 0, "protected": 0}

    with_attendance = set(
        await s.scalars(
            select(Attendance.rehearsal_id).where(Attendance.rehearsal_id.in_(solver_ids))
        )
    )
    with_reports = set(
        await s.scalars(
            select(Report.rehearsal_id).where(Report.rehearsal_id.in_(solver_ids))
        )
    )
    protected_ids = with_attendance | with_reports
    deletable_ids = solver_ids - protected_ids
    if deletable_ids:
        await s.execute(delete(Rehearsal).where(Rehearsal.id.in_(deletable_ids)))
        await s.commit()
    return {"deleted": len(deletable_ids), "protected": len(protected_ids)}


app = FastAPI(title="Stage Hub")
app.include_router(fastapi_users.get_auth_router(auth_backend), prefix="/api/auth", tags=["auth"])
app.include_router(api)

# The built frontend (npm run build). Served from the same address as /api, so the login cookie works
# with no CORS setup. Mounted last so /api routes win; skipped when there is no build (dev uses Vite).
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
