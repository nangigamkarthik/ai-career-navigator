"""Persist a bounded interview as one atomic, owner-scoped record."""

import json

from app import practice
from app.matching.schemas import missing, stale
from app.matching.service import latest

FIELDS = """SELECT s.id,s.job_id,j.title,j.company,j.number,s.category,s.difficulty,s.revision,
    jsonb_array_length(s.questions) AS total,s.created_at,s.ended_at,s.rubric"""
SOURCE = """ FROM public.interview_sessions s
    JOIN public.job_descriptions j ON (j.owner_id,j.id)=(s.owner_id,s.job_id)
    WHERE s.owner_id=:owner"""


async def listing(store):
    rows = await store.query(FIELDS + SOURCE + " ORDER BY s.created_at DESC,s.id")
    return [practice.PracticeSummary(**row) for row in rows.mappings()]


async def read(store, id, *, lock=False):
    sql = FIELDS + ",s.questions" + SOURCE + " AND s.id=:id"
    if lock:
        sql += " FOR UPDATE OF s"
    row = (await store.query(sql, id=id)).mappings().one_or_none()
    if row is None:
        raise missing()
    session = practice.PracticeSession(**row, plan=[])
    session.plan = practice.preparation(session.questions)
    return session


def encode(questions):
    return json.dumps([q.model_dump(mode="json") for q in questions])


async def create(store, data):
    job = await latest(store, data.job_id)
    if not job["confirmed"]:
        raise stale()
    id = (
        await store.query(
            """INSERT INTO public.interview_sessions
        (owner_id,job_id,category,difficulty,rubric,questions)
        VALUES(:owner,:job,:category,:difficulty,:rubric,CAST(:questions AS jsonb)) RETURNING id""",
            job=data.job_id,
            category=data.category,
            difficulty=data.difficulty,
            rubric=practice.RUBRIC,
            questions=encode(practice.questions(job, data)),
        )
    ).scalar_one()
    return await read(store, id)


async def answer(store, id, data):
    session = await read(store, id, lock=True)
    if not practice.submit(session, data):
        return session
    await store.query(
        """UPDATE public.interview_sessions
        SET revision=revision+1,questions=CAST(:questions AS jsonb),
        ended_at=CASE WHEN revision=jsonb_array_length(questions) THEN now() ELSE NULL END
        WHERE owner_id=:owner AND id=:id""",
        id=id,
        questions=encode(session.questions),
    )
    return await read(store, id)


async def remove(store, id, revision):
    session = await read(store, id, lock=True)
    if session.revision != revision:
        raise stale()
    await store.query(
        "DELETE FROM public.interview_sessions WHERE owner_id=:owner AND id=:id", id=id
    )
