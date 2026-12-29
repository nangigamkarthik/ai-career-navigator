import asyncio
from uuid import UUID

from app.retrieval.rank import TOKEN, Passage
from app.retrieval.semantic import search_rank

# Each branch authorizes rows before selecting recent revisions. Use one statement
# for a consistent view across profile, resume and job data.
CORPUS = """
SELECT 'profile' AS source,id,revision,collection AS label,data AS payload
FROM public.profile_facts WHERE owner_id=:owner AND :source IN ('all','profile')
AND confirmed_at IS NOT NULL AND data->>'status' IS DISTINCT FROM 'proposed'
UNION ALL
(SELECT 'resume',v.id,v.number,j.title,v.sections FROM public.resume_versions v
 JOIN public.match_analyses m ON (m.owner_id,m.id)=(v.owner_id,v.match_id)
 JOIN public.job_descriptions j ON (j.owner_id,j.id)=(m.owner_id,m.job_id)
 WHERE v.owner_id=:owner AND :source IN ('all','resume')
 ORDER BY v.created_at DESC,v.id LIMIT 20)
UNION ALL
SELECT 'job',id,number,title,requirements FROM (
 SELECT DISTINCT ON(series_id) id,number,title,requirements,confirmed
 FROM public.job_descriptions WHERE owner_id=:owner AND :source IN ('all','job')
 ORDER BY series_id,number DESC
) latest WHERE confirmed
"""

FIELDS = ("name", "description", "qualification", "institution", "employer", "title", "issuer")


def passages(rows, names):
    for row in rows:
        data = row.payload
        base = (row.source, row.id, row.revision)
        if row.source == "job":
            for item in data:
                yield Passage(
                    *base,
                    row.label + " · " + item["priority"],
                    "text",
                    item["text"],
                    item["span"][0],
                )
        elif row.source == "resume":
            for i, item in enumerate(data):
                yield Passage(
                    *base, row.label + " · " + item["heading"], f"sections/{i}/text", item["text"]
                )
        elif row.label == "skills":
            yield Passage(*base, "Skills", "skill/canonical_name", names[UUID(data["skill_id"])])
        else:
            label = row.label.title()
            if row.label == "projects":
                label += " · " + data["status"]
            for field in FIELDS:
                if data.get(field):
                    yield Passage(*base, label, "data/" + field, data[field])


def vocabulary(catalog):
    names = {s["id"]: s["canonical_name"] for s in catalog}
    aliases = {
        alias.casefold(): s["canonical_name"].casefold()
        for s in catalog
        for alias in s["aliases"]
        if TOKEN.fullmatch(alias) and TOKEN.fullmatch(s["canonical_name"])
    }
    return names, aliases


def retrieve(rows, catalog, query, mode):
    names, aliases = vocabulary(catalog)
    return search_rank(passages(rows, names), query, aliases, mode)


async def search(matching, token, data):
    async with matching.scoped(token) as store:
        rows = (await store.query(CORPUS, source=data.source)).all()
        catalog = await store.catalog()
    return await asyncio.to_thread(retrieve, rows, catalog, data.query, data.mode)
