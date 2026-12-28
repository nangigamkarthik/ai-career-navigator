from uuid import UUID, uuid4

from app.matching.schemas import MatchError
from app.tailoring.schemas import Change


def prepare(facts, selected, catalog, findings):
    """Create an extractive draft from the pinned selection, never job or upload prose."""
    chosen = [
        f
        for f in facts
        if f["id"] in selected and f.get("confirmed_at") and f["data"].get("status") != "proposed"
    ]
    if len(chosen) != len(selected):
        raise MatchError(409, "stale_input")
    priorities = {
        f["term"]: f["priority"]
        for f in findings
        if f["category"] == "skill" and f["status"] in ("covered", "omitted")
    }
    relevant = {
        e["id"]
        for f in findings
        if f["status"] in ("covered", "omitted", "partial")
        for e in f["evidence"]
    }
    skills = []
    bullets = []
    for fact in chosen:
        d = fact["data"]
        key = fact["id"]
        kind = fact["collection"]
        if kind == "skills":
            name = catalog.names[UUID(d["skill_id"])]
            skills.append({"name": name, "priority": priorities.get(name, "other"), "fact": key})
            continue
        if kind == "projects":
            prefix = f"{d['name']} ({d['status']})"
        elif kind == "experiences":
            prefix = f"{d['title']} at {d['employer']} ({d['kind']}, {d['start_date']} to {d.get('end_date') or 'present'})"
        elif kind == "education":
            prefix = d["qualification"]
        elif kind == "certifications":
            prefix = d["name"]
        else:
            prefix = "Achievement"
        body = d.get("description") or d.get("institution") or d.get("issuer")
        if kind == "certifications" and d.get("expires"):
            body += f" (expires {d['expires']})"
        bullets.append(
            (
                key not in relevant,
                Change(
                    id=uuid4(),
                    path=kind + "/" + key,
                    original=body,
                    proposed=prefix + " — " + body,
                    fact_ids=[key],
                    reason="Supports a reviewed requirement."
                    if key in relevant
                    else "Keep the confirmed context with this entry.",
                ),
            )
        )
    skills.sort(key=lambda s: ["required", "preferred", "other"].index(s["priority"]))
    skills = skills[:20]
    changes = []
    if skills:
        changes.append(
            Change(
                id=uuid4(),
                path="summary",
                original="",
                proposed="Skills include " + ", ".join(x["name"] for x in skills) + ".",
                fact_ids=[x["fact"] for x in skills],
                reason="Summarize confirmed skills, required terms first.",
            )
        )
    changes.extend(c for _, c in sorted(bullets, key=lambda pair: pair[0])[:10])
    if not changes:
        raise MatchError(409, "stale_input")
    return [dict(index=i, name=x["name"], priority=x["priority"]) for i, x in enumerate(skills)], [
        c.model_dump(mode="json") for c in changes
    ]


def render(changes, items, order, decisions):
    result = [Change.model_validate(c) for c in changes]
    if items:
        if sorted(order) != list(range(len(items))):
            raise MatchError(409, "stale_input")
        result[0].proposed = "Skills include " + ", ".join(items[i]["name"] for i in order) + "."
    for change in result:
        change.decision = decisions.get(str(change.id), "pending")
    return result
