import json

from app.profile.store import Store as ProfileStore

SUMMARY = "id,title,company,confirmed,number,created_at"
MATCH = """m.id,m.job_id,j.title,j.number,m.policy,m.evaluated_on,m.created_at,
          m.breakdown->'score' AS score"""
JOIN = """FROM public.match_analyses m JOIN public.job_descriptions j
        ON (m.owner_id,m.job_id)=(j.owner_id,j.id)"""


class Store(ProfileStore):
    async def lock(self, series):
        await self.query(
            "SELECT pg_advisory_xact_lock(hashtextextended(CAST(:owner AS text)||:series,32))",
            series=str(series),
        )

    async def jobs(self):
        return (
            (
                await self.query(f"""SELECT {SUMMARY} FROM (
             SELECT DISTINCT ON (series_id) {SUMMARY} FROM public.job_descriptions
             WHERE owner_id=:owner ORDER BY series_id,number DESC
        ) latest ORDER BY created_at DESC""")
            )
            .mappings()
            .all()
        )

    async def job(self, id):
        return (
            (
                await self.query(
                    f"""SELECT {SUMMARY},series_id,raw_text AS text,requirements,warnings
            FROM public.job_descriptions WHERE owner_id=:owner AND id=:id""",
                    id=id,
                )
            )
            .mappings()
            .one_or_none()
        )

    async def latest(self, series):
        return (
            await self.query(
                "SELECT max(number) FROM public.job_descriptions WHERE owner_id=:owner AND series_id=:series",
                series=series,
            )
        ).scalar_one()

    async def insert_job(
        self, series, number, title, company, source, requirements, confirmed, warnings
    ):
        return (
            await self.query(
                """INSERT INTO public.job_descriptions
            (owner_id,series_id,number,title,company,raw_text,requirements,confirmed,warnings)
            VALUES(:owner,:series,:number,:title,:company,:source,CAST(:requirements AS jsonb),:confirmed,CAST(:warnings AS jsonb))
            RETURNING id""",
                series=series,
                number=number,
                title=title,
                company=company,
                source=source,
                requirements=json.dumps([r.model_dump(mode="json") for r in requirements]),
                confirmed=confirmed,
                warnings=json.dumps(warnings),
            )
        ).scalar_one()

    async def delete_series(self, series):
        await self.query(
            "DELETE FROM public.job_descriptions WHERE owner_id=:owner AND series_id=:series",
            series=series,
        )

    async def latest_snapshot(self):
        return (
            await self.query("""SELECT id,number,facts FROM public.profile_snapshots
            WHERE owner_id=:owner ORDER BY number DESC LIMIT 1""")
        ).one_or_none()

    async def owns_snapshot(self, id):
        return (
            await self.query(
                "SELECT id FROM public.profile_snapshots WHERE owner_id=:owner AND id=:id", id=id
            )
        ).scalar_one_or_none()

    async def document(self, id):
        return (
            await self.query(
                """SELECT revision,result,corrections FROM public.documents
            WHERE owner_id=:owner AND id=:id FOR SHARE""",
                id=id,
            )
        ).one_or_none()

    async def recent(self):
        return (
            (
                await self.query(f"""SELECT {MATCH} {JOIN} WHERE m.owner_id=:owner
            ORDER BY m.created_at DESC LIMIT 20""")
            )
            .mappings()
            .all()
        )

    async def match(self, id):
        return (
            (
                await self.query(
                    f"""SELECT {MATCH},m.inputs,m.breakdown,s.number AS snapshot_number {JOIN}
            JOIN public.profile_snapshots s ON (s.owner_id,s.id)=(m.owner_id,m.snapshot_id)
            WHERE m.owner_id=:owner AND m.id=:id""",
                    id=id,
                )
            )
            .mappings()
            .one_or_none()
        )

    async def reuse(self, params):
        return (
            await self.query(
                """SELECT id FROM public.match_analyses WHERE owner_id=:owner
            AND digest=:digest AND policy=:policy AND evaluated_on=:day""",
                **params,
            )
        ).scalar_one_or_none()

    async def save_match(self, inputs, breakdown, params):
        return (
            await self.query(
                """INSERT INTO public.match_analyses(owner_id,job_id,snapshot_id,
            document_id,inputs,breakdown,digest,policy,evaluated_on)
            VALUES(:owner,:job,:snapshot,:doc,CAST(:inputs AS jsonb),CAST(:result AS jsonb),:digest,:policy,:day)
            ON CONFLICT(owner_id,digest,policy,evaluated_on) DO NOTHING RETURNING id""",
                job=inputs.job_id,
                snapshot=inputs.snapshot_id,
                doc=inputs.document_id,
                inputs=inputs.model_dump_json(),
                result=breakdown.model_dump_json(),
                **params,
            )
        ).scalar_one_or_none()
