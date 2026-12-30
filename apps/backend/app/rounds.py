"""Manual interview scheduling for a private application."""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, field_validator

from app.matching.schemas import missing, stale
from app.profile.schemas import Input


class RoundFields(Input):
    title: str = Field(min_length=1, max_length=120)
    mode: Literal["video", "phone", "in_person"]
    starts_at: AwareDatetime
    state: Literal["scheduled", "completed", "cancelled"]
    notes: str | None = Field(min_length=1, max_length=4000)

    @field_validator("starts_at", mode="before")
    @classmethod
    def require_timestamp(cls, value):
        if not isinstance(value, str) or value[10:11] != "T":
            raise ValueError("Use an ISO timestamp with a time zone")
        return value


class InterviewRound(RoundFields):
    id: UUID


class SaveRound(RoundFields):
    revision: int = Field(strict=True, ge=1, le=2147483647)
    round_id: UUID | None


class RemoveRound(Input):
    revision: int = Field(strict=True, ge=1, le=2147483647)
    remove_round_id: UUID


async def write(store, id, data):
    # Serialize all schedule changes on the application. Any missing child
    # raises inside the transaction so the revision increment rolls back too.
    result = await store.query(
        """UPDATE public.job_applications SET revision=revision+1
        WHERE owner_id=:owner AND id=:id AND revision=:revision RETURNING revision""",
        id=id,
        revision=data.revision,
    )
    if result.scalar_one_or_none() is None:
        exists = await store.query(
            "SELECT id FROM public.job_applications WHERE owner_id=:owner AND id=:id", id=id
        )
        if exists.scalar_one_or_none() is None:
            raise missing()
        raise stale()
    if isinstance(data, RemoveRound):
        changed = await store.query(
            """DELETE FROM public.interview_rounds
           WHERE owner_id=:owner AND application_id=:id AND id=:round_id RETURNING id""",
            id=id,
            round_id=data.remove_round_id,
        )
    elif data.round_id is None:
        changed = await store.query(
            """INSERT INTO public.interview_rounds
            (owner_id,application_id,title,mode,starts_at,state,notes)
            VALUES(:owner,:id,:title,:mode,:starts_at,:state,:notes) RETURNING id""",
            id=id,
            **data.model_dump(exclude={"round_id", "revision"}),
        )
    else:
        changed = await store.query(
            """UPDATE public.interview_rounds SET title=:title,
            mode=:mode,starts_at=:starts_at,state=:state,notes=:notes
            WHERE owner_id=:owner AND application_id=:id AND id=:round_id RETURNING id""",
            id=id,
            **data.model_dump(exclude={"revision"}),
        )
    if changed.scalar_one_or_none() is None:
        raise missing()
