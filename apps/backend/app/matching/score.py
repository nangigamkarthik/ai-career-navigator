"""Pure coverage calculation. No system clock, I/O or model calls."""

import re
from datetime import date
from fractions import Fraction
from uuid import UUID

from app.matching.extract import phrase
from app.matching.schemas import Breakdown, Component, Evidence, Finding

POLICY = "coverage-v1"
LABEL = (
    "Application estimate. Employers use their own criteria. This does not predict shortlisting."
)


def evidence(facts, catalog):
    result = []
    for fact in facts:
        d = fact["data"]
        kind = fact["collection"]
        if not fact.get("confirmed_at") or d.get("status") == "proposed":
            continue
        if kind == "skills":
            label, detail = (
                catalog.names[UUID(str(d["skill_id"]))],
                "Confirmed skill",
            )
        elif kind == "projects":
            label, detail = d["name"], d["status"] + " · " + d["description"]
        elif kind == "experiences":
            label = d["title"] + " · " + d["employer"]
            detail = f"{d['kind']} · {d['start_date']} to {d.get('end_date') or 'present'} · {d['description']}"
        elif kind == "education":
            label, detail = d["qualification"], d["institution"]
        elif kind == "certifications":
            label, detail = d["name"], d["issuer"]
        else:
            label, detail = "Achievement", d["description"]
        result.append(Evidence(id=fact["id"], label=label, detail=detail, collection=kind))
    return result


def months(intervals, today):
    # Use complete elapsed months in the union of half-open employment periods.
    merged = []
    for start, end in sorted((a, min(b or today, today)) for a, b in intervals):
        if start >= end:
            continue
        if merged and merged[-1][1] >= start:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return sum((b.year - a.year) * 12 + b.month - a.month - (b.day < a.day) for a, b in merged)


def minimum(text):
    if re.search(
        r"\b(?:up to|less than|preferred|no|under|maximum|more than)\b|\d\s*(?:-|–|to|\.)\s*\d",
        text,
        re.I,
    ):
        return None
    values = re.findall(r"\b([0-9]{1,3})\s*\+?\s*(years?|yrs?|months?)\b", text, re.I)
    if len(values) != 1:
        return None
    n, unit = values[0]
    return int(n) * (1 if unit.lower().startswith("month") else 12) or None


def weighted(parts):
    weight = sum(p.weight for p in parts if p.total)
    if not weight:
        return None
    exact = sum(Fraction(p.weight * p.covered, p.total) for p in parts if p.total)
    return float(round(100 * exact / weight, 2))


def compare(job, facts, selected, catalog, today, resume=None):
    all_facts = evidence(facts, catalog)
    chosen = [f for f in all_facts if f.id in selected]
    skills = {}
    for f in all_facts:
        if f.collection not in ("skills", "projects", "experiences"):
            continue
        content = (
            f.label if f.collection == "skills" else f.label + "\n" + f.detail.partition(" · ")[2]
        )
        for key in catalog.terms(content):
            skills.setdefault(key, []).append(f)
    visible = catalog.terms(resume) if resume is not None else None
    findings = []
    warnings = list(job.warnings)
    components = []

    def record(r, status, refs, advice, term=None):
        a, b = r.span
        line = job.text[job.text.rfind("\n", 0, a) + 1 :].split("\n", 1)[0]
        source = line if len(line) <= 220 else job.text[max(0, a - 45) : b + 45]
        snippets = [f.model_copy(update={"detail": f.detail[:220]}) for f in refs[:3]]
        findings.append(
            Finding(
                term=term or r.text,
                category=r.category,
                priority=r.priority,
                source=source,
                status=status,
                evidence=snippets,
                advice=advice,
            )
        )

    def component(name, weight, covered, total, reason="No reviewed terms apply."):
        components.append(
            Component(
                name=name,
                weight=weight,
                covered=covered,
                total=total,
                reason=None if total else reason,
            )
        )

    def present(term, text):
        return bool(re.search(phrase(term), text, re.I))

    reviewed = []
    for r in job.requirements:
        if r.category in ("education", "eligibility", "location"):
            refs = [
                f
                for f in chosen
                if r.category == "education"
                and f.collection == "education"
                and present(r.text, f.label)
            ]
            status = "met" if refs and (resume is None or present(r.text, resume)) else "unknown"
            record(
                r, status, refs, "Check this separately with the employer. Excluded from the score."
            )
        elif r.category == "responsibility" or r.priority == "unknown":
            record(r, "unknown", [], "Review manually. Excluded from the score.")
            if r.priority == "unknown":
                warnings.append("Unclear priorities are excluded. Review the posting.")
        else:
            reviewed.append(r)

    counted = set()
    for priority, name, weight in (
        ("required", "Required skills", 50),
        ("preferred", "Preferred skills", 15),
    ):
        covered = total = 0
        for r in reviewed:
            if r.category != "skill" or r.priority != priority:
                continue
            if r.skill_id in counted:
                warnings.append("Duplicate skills count once. Required takes precedence.")
                continue
            counted.add(r.skill_id)
            total += 1
            refs = skills.get(r.skill_id, [])
            included = [f for f in refs if f.id in selected]
            if included and (visible is None or r.skill_id in visible):
                covered += 1
                status, advice = "covered", "Check the cited evidence and wording."
            elif refs:
                status, advice = "omitted", "Include this reviewed evidence if relevant."
            elif visible is not None and r.skill_id in visible:
                status, advice = (
                    "unverified",
                    "Verify the mention in your profile before claiming it.",
                )
            else:
                status, advice = (
                    "missing",
                    "No evidence in this review. Add genuine evidence or plan practice.",
                )
            record(r, status, included or refs, advice, catalog.names[r.skill_id])
        component(name, weight, covered, total)

    experience = [r for r in reviewed if r.category == "experience"]
    limits = {minimum(r.text) if r.priority == "required" else None for r in experience}
    target = next(iter(limits)) if len(limits) == 1 else None
    if target:
        refs = [
            f
            for f in chosen
            if f.collection == "experiences"
            and (resume is None or all(present(part, resume) for part in f.label.split(" · ")))
        ]
        ids = {f.id for f in refs}
        intervals = []
        for f in facts:
            if str(f["id"]) in {str(key) for key in ids}:
                d = f["data"]
                intervals.append(
                    (
                        date.fromisoformat(d["start_date"]),
                        date.fromisoformat(d["end_date"]) if d.get("end_date") else None,
                    )
                )
        amount = months(intervals, today)
        record(
            experience[0],
            "covered" if amount >= target else "partial" if amount else "missing",
            refs,
            f"{amount} of {target} months. Check which roles and internships count.",
        )
        component("Experience months", 15, min(amount, target), target)
    else:
        for r in experience:
            record(r, "unknown", [], "Check the minimum relevant months.")
        if experience:
            warnings.append("Experience minimum is ambiguous or optional. No months scored.")
        component("Experience months", 15, 0, 0, "No single explicit required minimum.")

    for kind, name in (("project", "Project topics"), ("keyword", "Other keywords")):
        terms = {r.text.casefold(): r for r in reviewed if r.category == kind}
        covered = 0
        for r in terms.values():
            refs = [
                f
                for f in chosen
                if (kind != "project" or f.collection == "projects")
                and present(r.text, f.label + "\n" + f.detail)
            ]
            ok = refs and (resume is None or present(r.text, resume))
            if ok:
                covered += 1
            record(
                r,
                "covered" if ok else "missing",
                refs,
                "Check context." if ok else "Review the exact phrase and supporting work.",
            )
        component(name, 10, covered, len(terms))
    weight = sum(p.weight for p in components if p.total)
    if not weight:
        warnings.append("No assessable requirements. Review priorities and terms.")
    return Breakdown(
        score=weighted(components),
        skills_score=weighted(components[:2]),
        weight=weight,
        components=components,
        findings=findings,
        warnings=list(dict.fromkeys(warnings)),
        label=LABEL,
    )
