"""Only canonical skill labels and priority buckets cross the local model boundary."""

import http.client
import json
import os
import re

from pydantic import BaseModel, ConfigDict, Field, StrictInt

VERSION = "rank-v1"
PROMPT = "Rank these resume skills by relevance within each priority. Required first, preferred second, other last. Return only a JSON object with order, a permutation of the supplied integer indices. No text or additional fields."


class Ranking(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    order: list[StrictInt] = Field(min_length=1, max_length=20)


def ollama(items, model):
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+(?::[a-zA-Z0-9_.-]+)?", model) or "cloud" in model.lower():
        raise ValueError("Unsupported local model")
    payload = json.dumps(
        dict(
            model=model,
            stream=False,
            system=PROMPT,
            prompt=json.dumps(items),
            format=Ranking.model_json_schema(),
            options={"temperature": 0, "num_predict": 128, "num_ctx": 2048},
        )
    )
    connection = http.client.HTTPConnection("host.docker.internal", 11434, timeout=6)
    try:
        connection.request(
            "POST", "/api/generate", body=payload, headers={"Content-Type": "application/json"}
        )
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("Unavailable")
        body = response.read(32769)
        if len(body) > 32768:
            raise ValueError("Too large")
        return json.loads(body)["response"]
    finally:
        connection.close()


def rank(items, mode, generate=ollama):
    fallback = list(range(len(items)))
    if mode == "rules":
        return fallback, "rules", None
    if len(items) < 2:
        return fallback, "rules", "Too few confirmed skills to rank."
    model = os.getenv("NAVIGATOR_LOCAL_MODEL", "")
    if not model:
        return fallback, "rules", "Local model is disabled."
    try:
        result = Ranking.model_validate_json(generate(items, model))
        if sorted(result.order) != fallback or [items[i]["priority"] for i in result.order] != [
            x["priority"] for x in items
        ]:
            raise ValueError("Invalid ranking")
        return result.order, "local", None
    except Exception:
        return fallback, "rules", "Local ranking was unavailable or failed validation."
