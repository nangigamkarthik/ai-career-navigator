"""Single-turn evidence questions. Only verified skill records support skill answers."""

import re

from pydantic import BaseModel, Field

from app.profile.schemas import Input
from app.retrieval.rank import TOKEN, Citation, tokens
from app.retrieval.service import CORPUS, passages, vocabulary


class Question(Input):
    question: str = Field(min_length=1, max_length=160)


class Answer(BaseModel):
    answer: str
    citations: list[Citation]
    insufficient: bool
    suggestion: str


# Each pattern selects an evidence type. Never infer an ability from a mention.
QUESTIONS = {
    "skill": r"is (.+?) (?:a|my) confirmed skill",
    "job": r"which jobs mention (.+?)",
    "resume": r"which (?:approved )?resumes mention (.+?)",
    "project": r"which projects mention (.+?)",
    "all": r"where (?:is (.+?) mentioned|do i mention (.+?))",
}
GUIDES = {
    "skill": "Review the skill in Career profile before using it in an application.",
    "job": "Check each priority. A posting describes employer needs only.",
    "resume": "Compare the approved wording with your current profile before reuse.",
    "project": "Check the project status before describing any work as complete.",
    "all": "Review the context. A mention alone cannot establish a qualification.",
}
NAMES = {"job": "job posting", "resume": "approved resume", "project": "project", "all": "record"}


def parse(question):
    value = " ".join(question.split()).removesuffix("?").strip()
    for kind, pattern in QUESTIONS.items():
        if match := re.fullmatch(pattern, value, re.I):
            topic = match[match.lastindex].strip()
            if re.fullmatch(r"[\w.+#-]+(?: [\w.+#-]+){0,5}", topic) and TOKEN.search(topic):
                return kind, topic
    return None, ""


def decline(message, tip):
    return Answer(answer=message, citations=[], insufficient=True, suggestion=tip)


def compose(kind, topic, candidates, aliases):
    """Require the ordered topic in a single passage and keep one citation per record."""
    wanted = [word for word, _, _ in tokens(topic, aliases)]
    found = {}
    for p in candidates:
        if kind == "skill" and (p.source != "profile" or p.path != "skill/canonical_name"):
            continue
        if kind == "project" and (p.source != "profile" or not p.label.startswith("Projects · ")):
            continue
        if kind in ("resume", "job") and p.source != kind:
            continue
        parts = list(tokens(p.text, aliases))
        words = [w for w, _, _ in parts]
        if kind == "skill" and aliases.get(topic.casefold(), topic.casefold()) != p.text.casefold():
            continue
        for i in range(len(words) - len(wanted) + 1):
            if words[i : i + len(wanted)] != wanted:
                continue
            start, end = parts[i][1], parts[i + len(wanted) - 1][2]
            if end - start > 320:
                continue
            left = max(0, start - 90, end - 320)
            excerpt = p.text[left : left + 320]
            found.setdefault(
                (p.source, p.source_id),
                Citation(
                    source=p.source,
                    source_id=p.source_id,
                    revision=p.revision,
                    label=p.label,
                    path=p.path,
                    start=p.offset + left,
                    end=p.offset + left + len(excerpt),
                    excerpt=excerpt,
                ),
            )
            break
    if not found:
        return decline(
            "I couldn’t find supporting evidence in the selected records.",
            "Check the wording or confirm the relevant entry. Missing evidence does not mean missing ability.",
        )
    hits = sorted(found.values(), key=lambda c: (c.source, -c.revision, str(c.source_id)))[:5]
    if kind == "skill":
        text = f"Your profile lists {hits[0].excerpt} as a confirmed skill [1]."
    else:
        refs = " ".join(f"[{n}]" for n in range(1, len(hits) + 1))
        noun = NAMES[kind] + ("s" if len(found) != 1 else "")
        text = f"I found {len(found)} {noun} mentioning “{topic}”. {refs}"
        if len(found) > len(hits):
            text += " Showing five examples."
    return Answer(answer=text, citations=hits, insufficient=False, suggestion=GUIDES[kind])


async def ask(service, token, data):
    async with service.scoped(token) as store:
        kind, topic = parse(data.question)
        if not kind:
            return decline(
                "I can only check confirmed skills and find mentions.",
                "Choose an example question and replace the topic.",
            )
        source = "profile" if kind in ("skill", "project") else kind
        rows = (await store.query(CORPUS + " ORDER BY 1, 2", source=source)).all()
        catalog = await store.catalog()
        names, aliases = vocabulary(catalog)
        return compose(kind, topic, passages(rows, names), aliases)
