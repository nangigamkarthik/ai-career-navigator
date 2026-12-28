"""Rules propose spans. The reviewer can change their category and priority."""

import re

from app.matching.schemas import MatchError, Requirement

REQUIRED = re.compile(
    r"\b(required?|requires|must(?: have)?|mandatory|essential|minimum|requirements?)\b", re.I
)
PREFERRED = re.compile(
    r"\b(preferred|prefer(?:s|red)?|nice[- ]to[- ]have|bonus|desirable|optional|a plus)\b", re.I
)
UNCERTAIN = re.compile(r"\b(not required|no need|without|not necessary|either|or)\b", re.I)
SKIP = {
    "and",
    "or",
    "the",
    "an",
    "a",
    "in",
    "to",
    "of",
    "on",
    "with",
    "for",
    "is",
    "as",
    "at",
    "by",
    "from",
    "we",
    "you",
    "required",
    "preferred",
    "must",
    "have",
    "skills",
    "experience",
}


def phrase(term):
    # A single C must never consume the prefix of C++ or C#.
    return r"(?<![\w+#])" + re.escape(term) + r"(?![\w+#])"


class Catalog:
    def __init__(self, rows):
        self.names = {r["id"]: r["canonical_name"] for r in rows}
        self.ids = {
            word.casefold(): r["id"] for r in rows for word in [r["canonical_name"], *r["aliases"]]
        }
        self.pattern = re.compile(
            "|".join(phrase(w) for w in sorted(self.ids, key=len, reverse=True)), re.I
        )

    def hits(self, text):
        for m in self.pattern.finditer(text):
            key = self.ids.get(m[0].casefold())
            if key is not None:
                yield m, key

    def terms(self, text):
        return {key for _, key in self.hits(text)}

    def validate(self, source, requirements):
        hits = {m.span(): key for m, key in self.hits(source)}
        for r in requirements:
            start, end = r.span
            if end > len(source) or source[start:end] != r.text:
                raise MatchError(422, "invalid_source")
            if r.category == "skill":
                key = hits.get(r.span)
                if not key or r.skill_id not in (None, key):
                    raise MatchError(422, "invalid_skill")
                r.skill_id = key
            elif r.skill_id or (
                r.category == "keyword" and (r.text.casefold() in SKIP or self.terms(r.text))
            ):
                raise MatchError(422, "invalid_term")


def priority(text, default):
    req, pref = REQUIRED.search(text), PREFERRED.search(text)
    if UNCERTAIN.search(text) or (req and pref):
        return "unknown"
    return "required" if req else "preferred" if pref else default


def suggest(text, catalog):
    items = []
    warnings = []
    title, company = None, None
    current = "unknown"
    section = None

    def add(kind, value, start, importance, key=None):
        if len(items) >= 100 or len(value) > 500:
            if not warnings:
                warnings.append("Some suggestions were skipped. Review the original posting.")
            return
        items.append(
            Requirement(
                category=kind,
                text=value,
                priority=importance,
                span=(start, start + len(value)),
                skill_id=key,
            )
        )

    for match in re.finditer(r"[^\r\n;]+", text):
        line = match[0].strip().lstrip("•*- ").strip()
        if not line:
            continue
        begin = match.start() + match[0].find(line)
        meta = re.fullmatch(r"(title|role|company|employer)\s*:\s*(.+)", line, re.I)
        if meta:
            if meta[1].lower() in ("title", "role"):
                title = meta[2][:160]
            else:
                company = meta[2][:160]
            continue
        heading = line.rstrip(":").casefold().strip()
        if heading in (
            "responsibilities",
            "duties",
            "education",
            "eligibility",
            "location",
            "projects",
            "keywords",
            "experience",
        ):
            section = {
                "duties": "responsibility",
                "responsibilities": "responsibility",
                "projects": "project",
                "keywords": "keyword",
            }.get(heading, heading)
            current = "unknown"
            continue
        if re.fullmatch(
            r"(?:(?:required|preferred|minimum|essential|mandatory|optional|nice[- ]to[- ]have|bonus|must[- ]have)\s*)?(?:skills|qualifications|requirements|technologies)?",
            heading,
        ):
            current = priority(heading.replace("-", " "), "unknown")
            section = "skill"
            continue
        if (
            title is None
            and not items
            and ":" not in line
            and len(line) <= 160
            and not (REQUIRED.search(line) or PREFERRED.search(line))
        ):
            title = line
        for clause in re.finditer(
            r".+?(?:[.!?](?=\s|$)|,(?=\s*(?:and\s+)?(?:prefers?|preferred|required|must|bonus)\b)|$)",
            line,
            re.I,
        ):
            part = clause[0].strip()
            if not part:
                continue
            start = begin + clause.start() + clause[0].find(part)
            level = priority(part, current)
            kind = section
            for name, pattern in (
                ("education", r"\b(degree|bachelor|master's|diploma|education|phd)\b"),
                (
                    "eligibility",
                    r"\b(visa|eligibility|authorized|authorised|work permit|sponsorship)\b",
                ),
                ("location", r"\b(location|remote|hybrid|on-site|onsite)\b"),
                ("experience", r"\b(experience|years?|months?|yrs?)\b"),
                ("project", r"\bprojects?\b"),
                ("keyword", r"^keywords?\s*:"),
                (
                    "responsibility",
                    r"^(responsibilities|duties|build|maintain|design|develop|manage)\b",
                ),
            ):
                if re.search(pattern, part, re.I):
                    kind = name
                    break
            hits = list(catalog.hits(part))
            for m, key in hits:
                add("skill", m[0], start + m.start(), level, key)
            if kind in ("project", "keyword") or (
                not hits and (kind == "skill" or level != "unknown") and kind in (None, "skill")
            ):
                for term in re.finditer(r"[^,|]+", part):
                    value = re.sub(
                        r"^(?:projects?|keywords?|required|preferred|skills?)\s*:\s*",
                        "",
                        term[0].strip(),
                        flags=re.I,
                    ).strip(" .")
                    if (
                        value
                        and value.casefold() not in SKIP
                        and (kind == "project" or not catalog.terms(value))
                    ):
                        add(
                            "project" if kind == "project" else "keyword",
                            value,
                            start + term.start() + term[0].find(value),
                            level,
                        )
            elif kind and kind != "skill":
                add(kind, part, start, level)
    return title or "Untitled job", company, items, warnings
