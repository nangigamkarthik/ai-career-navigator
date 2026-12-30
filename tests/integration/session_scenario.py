"""Run only inside the disposable API container via compose_smoke.py."""

import concurrent.futures
import http.client
import json
import secrets
import time
from threading import Barrier


def call(path, data=None, headers=None, *, delete=False, verb=None):
    client = http.client.HTTPConnection("localhost", 8000, timeout=12)
    hdr = {"Origin": "http://127.0.0.1:13210", **(headers or {})}
    if data is not None:
        hdr["Content-Type"] = "application/json"
    method = "GET" if data is None and path not in ("auth/logout", "auth/refresh") else "POST"
    if path == "me" and data is not None:
        method = "DELETE" if delete else "PATCH"
    client.request(verb or method, "/api/v1/" + path, json.dumps(data) if data else None, hdr)
    result = client.getresponse()
    assert result.getheader("cache-control") == "no-store"
    content = result.read()
    if result.status == 200 and path.startswith("resume-exports/"):
        assert result.getheader("Content-Type") == "application/pdf"
        assert result.getheader("X-Content-Type-Options") == "nosniff"
        body = content
    else:
        body = json.loads(content) if content else None
    if result.status == 202 and delete:
        assert body == {"status": "deleting"}
        cookie = result.getheader("Set-Cookie", "").lower()
        for flag in (
            "navigator_refresh=",
            "max-age=0",
            "path=/api/v1/auth",
            "httponly",
            "samesite=strict",
        ):
            assert flag in cookie
    elif result.status == 202:
        assert result.getheader("Location") == "/api/v1/background-jobs/" + body["id"]
    if result.status == 200 and path.startswith("downloads/"):
        assert (
            result.getheader("Content-Disposition")
            == 'attachment; filename="career-navigator-account.json"'
        )
        assert result.getheader("X-Content-Type-Options") == "nosniff"
    cookie = result.getheader("Set-Cookie", "").split(";")[0]
    client.close()
    return result.status, body, cookie


def export_account(bearer, second, password, winner):
    headers = {**bearer, "Idempotency-Key": secrets.token_hex(16)}
    assert call("me/export", {"password": secrets.token_hex(20)}, headers)[0] == 401
    data = {"password": password}
    assert call("me/export", {**data, "owner_id": winner["id"]}, headers)[0] == 422
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        submissions = list(pool.map(lambda _: call("me/export", data, headers), range(2)))
    assert all(code == 202 for code, _, _ in submissions)
    job = submissions[0][1]["id"]
    assert submissions[1][1]["id"] == job
    status = "background-jobs/" + job
    download = "downloads/" + job
    for path in (status, download):
        assert call(path, headers=second)[0] == 404
        assert call(path)[0] == 401
    for _ in range(40):
        code, ref, _ = call(status, headers=bearer)
        assert code == 200
        if ref["status"] == "succeeded":
            break
        assert ref["status"] in ("running", "queued") and not ref["result_url"]
        time.sleep(0.25)
    assert ref["result_url"] == "/api/v1/" + download
    code, archive, _ = call(download, headers=bearer)
    assert code == 200 and archive["schema_version"] == 1
    assert set(archive) == {"schema_version", "exported_at", "account", "settings"}
    assert set(archive["account"]) == {"id", "email", "role", "created_at"}
    assert (
        archive["account"]["email"] == winner["email"] and archive["account"]["id"] == winner["id"]
    )
    assert archive["settings"] == {**winner["settings"], "revision": winner["revision"]}
    assert password not in str(archive)
    print("PASS authenticated export, duplicate submissions, private status and archive")
    return download


def upload(user, key, data, name="synthetic.pdf"):
    boundary = secrets.token_hex(16)
    body = (
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="kind"\r\n\r\nresume\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode()
        + data
        + f"\r\n--{boundary}--\r\n".encode()
    )
    client = http.client.HTTPConnection("localhost", 8000, timeout=10)
    client.request(
        "POST",
        "/api/v1/documents",
        body,
        {
            **user,
            "Origin": "http://127.0.0.1:13210",
            "Content-Type": "multipart/form-data; boundary=" + boundary,
            "Idempotency-Key": key,
        },
    )
    res = client.getresponse()
    ref = json.loads(res.read())
    if res.status == 202:
        assert res.getheader("Location") == "/api/v1/background-jobs/" + ref["id"]
    client.close()
    return res.status, ref


def documents(first, second):
    from resume_samples import sample_docx, sample_pdf

    key = secrets.token_hex(16)
    content = sample_pdf(["Skills", "Document sentinel 4093"])
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        a, b = pool.map(lambda _: upload(first, key, content), range(2))
    assert a[0] == b[0] == 202, (a[0], b[0])
    job = a[1]["id"]
    assert b[1]["id"] == job
    assert upload(first, key, sample_pdf())[0] == 409
    assert call("documents", headers=second)[1] == []
    path = "documents/" + job
    for route in (path, "background-jobs/" + job):
        assert call(route, headers=second)[0] == 404
        assert call(route)[0] == 401

    def wait(id, owner=first):
        for _ in range(80):
            status, ref, _ = call("background-jobs/" + id, headers=owner)
            assert status == 200, status
            if ref["status"] in ("succeeded", "failed"):
                return ref
            time.sleep(0.25)
        raise AssertionError("Document worker stalled")

    assert wait(job)["result_url"] == "/api/v1/" + path
    doc = call(path, headers=first)[1]
    assert doc["sections"][0]["text"] == "Document sentinel 4093"
    change = {"revision": doc["revision"], "corrections": ["Python"]}
    assert call(path, change, second, verb="PATCH")[0] == 404
    status, draft, _ = call(path, change, first, verb="PATCH")
    assert status == 200 and draft["sections"][0]["correction"] == "Python"
    assert draft["sections"][0]["text"] == doc["sections"][0]["text"]
    assert call(path, change, first, verb="PATCH")[0] == 409

    def remove(owner, revision):
        return call(path, headers={**owner, "If-Match": f'"{revision}"'}, verb="DELETE")[0]

    assert remove(second, draft["revision"]) == 404
    assert remove(first, doc["revision"]) == 409
    assert remove(first, draft["revision"]) == 204
    assert call(path, headers=first)[0] == 404
    assert call("background-jobs/" + job, headers=first)[0] == 404
    for name, raw, expected in [
        ("demo.docx", sample_docx(), "succeeded"),
        (
            "unsafe.docx",
            sample_docx(extra=("word/vbaProject.bin", "blocked")),
            "failed",
        ),
        ("blank.pdf", sample_pdf([]), "succeeded"),
    ]:
        code, ref = upload(first, secrets.token_hex(16), raw, name)
        assert code == 202
        result = wait(ref["id"])
        assert result["status"] == expected
        if expected == "failed":
            assert result["error_code"] == "invalid_document"
        if name == "blank.pdf":
            assert call("documents/" + ref["id"], headers=first)[1]["warnings"] == ["no_text"]
    print(
        "PASS local PDF and DOCX, unsafe file, blank fallback, duplicate, ownership, revision and removal"
    )


def basics():
    return {
        "display_name": "Synthetic Learner",
        "summary": "Profile sentinel 8931",
        "locations": ["Pune"],
        "roles": ["Developer"],
        "interests": ["Databases"],
        "revision": 0,
    }


def tailoring(first, second, match):
    data = {"match_id": match["id"], "mode": "local", "template": "classic"}
    auth = {**first, "Idempotency-Key": secrets.token_hex(16)}
    assert call("tailorings", data, {**auth, **second})[0] == 404
    code, ref, _ = call("tailorings", data, auth)
    assert code == 202, code
    key = ref["id"]
    assert call("tailorings", data, auth)[1]["id"] == key
    assert call("tailorings", {**data, "mode": "rules"}, auth)[0] == 409
    path = "tailorings/" + key
    status = "background-jobs/" + key
    for route in (path, status, "matches/" + match["id"] + "/tailoring"):
        assert call(route, headers=second)[0] == 404
    for _ in range(60):
        code, job, _ = call(status, headers=first)
        assert code == 200, code
        if job["status"] == "succeeded":
            break
        time.sleep(0.25)
    assert job["result_url"] == "/api/v1/" + path
    code, draft, _ = call(path, headers=first)
    assert code == 200 and draft["used"] == "rules"
    assert "ongoing" in draft["changes"][1]["proposed"]
    assert "Docker" not in str(draft)
    route = path + "/changes/" + draft["changes"][0]["id"]
    edit = {"decision": "accept", "revision": 1}
    assert call(route, edit, second, verb="PATCH")[0] == 404
    assert call(route, {**edit, "proposed": "invented"}, first, verb="PATCH")[0] == 422
    assert call(route, edit, first, verb="PATCH")[1]["revision"] == 2
    assert call(route, edit, first, verb="PATCH")[0] == 409
    assert (
        call(route, {"decision": "reject", "revision": 2}, first, verb="PATCH")[1]["changes"][0][
            "decision"
        ]
        == "reject"
    )
    print("PASS private proposals, fallback, citations, idempotency and decisions")
    approve = path + "/approve"
    assert call(approve, {"revision": 3}, first)[0] == 409
    project = path + "/changes/" + draft["changes"][1]["id"]
    assert call(project, {"revision": 3, "decision": "accept"}, first, verb="PATCH")[0] == 200
    assert call(approve, {"revision": 3}, first)[0] == 409
    assert call(approve, {"revision": 4}, second)[0] == 404
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: call(approve, {"revision": 4}, first), range(2)))
    assert sorted(r[0] for r in results) == [201, 409], [r[0] for r in results]
    saved = next(r[1] for r in results if r[0] == 201)
    assert saved["number"] == 1 and len(saved["sections"]) == 1
    assert saved["sections"][0]["text"] == draft["changes"][1]["proposed"]
    assert call(route, {**edit, "revision": 4}, first, verb="PATCH")[0] == 409
    version = "resume-versions/" + saved["id"]
    history = "matches/" + match["id"] + "/versions"
    assert call(history, headers=first)[1] == [saved]
    for url in (version, history):
        assert call(url, headers=second)[0] == 404
    fmt = {"format": "pdf", "template": "classic"}
    assert call(version + "/exports", fmt, {**auth, **second})[0] == 404
    code, job, _ = call(version + "/exports", fmt, auth)
    assert code == 202, code
    assert call(version + "/exports", fmt, auth)[1]["id"] == job["id"]
    download = "resume-exports/" + job["id"]
    for _ in range(60):
        job = call("background-jobs/" + job["id"], headers=first)[1]
        if job["status"] not in ("queued", "running"):
            break
        time.sleep(0.25)
    assert job["status"] == "succeeded", job["status"]
    assert call(download, headers=second)[0] == 404
    from io import BytesIO

    from pypdf import PdfReader

    pdf = PdfReader(BytesIO(call(download, headers=first)[1]))
    assert saved["sections"][0]["text"] in pdf.pages[0].extract_text()
    print("PASS competing approvals, private version and extracted PDF")
    pending = call("tailorings", data, {**first, "Idempotency-Key": secrets.token_hex(16)})[1]
    return "tailorings/" + pending["id"], version, saved


def matching(check, second, snapshot, first):
    source = "Title: Posting sentinel 1914\nRequired: Postgres and SQL\nPreferred: Docker"
    check("jobs", 401, user={})
    check("jobs", 422, {"text": source, "owner_id": "forged"})
    job = check("jobs", 201, {"text": source})
    check("applications", 409, {"job_id": job["id"]})
    check("interviews", 409, {"job_id": job["id"], "category": "technical", "difficulty": "easy"})
    path = "jobs/" + job["id"]
    check(path, 404, user=second)
    assert not check("jobs", 200, user=second)["jobs"]
    assert len(job["requirements"]) == 3
    inputs = {
        "job_id": job["id"],
        "snapshot_id": snapshot["id"],
        "fact_ids": [snapshot["facts"][1]["id"]],
    }
    check("matches", 409, inputs)
    review = {
        "title": "Test analyst",
        "confirm": True,
        "requirements": job["requirements"],
    }
    check(path + "/revisions", 404, review, second)
    check(
        path + "/revisions",
        422,
        {**review, "requirements": [{**job["requirements"][0], "span": [0, 1]}]},
    )
    confirmed = check(path + "/revisions", 201, review)
    check(path + "/revisions", 409, review)
    assert not check(path, 200)["confirmed"]
    inputs["job_id"] = confirmed["id"]
    check("matches", 404, inputs, second)
    check("matches", 422, {**inputs, "score": 100})
    result = check("matches", 201, inputs)
    assert result["score"] == 38.46 and result["weight"] == 65
    assert check("matches", 200, inputs) == result
    check("matches/" + result["id"], 404, user=second)
    assert check("matches/" + result["id"], 200) == result
    again = check("matches", 201, {**inputs, "fact_ids": [f["id"] for f in snapshot["facts"]]})
    assert again["id"] != result["id"]
    check("jobs/" + confirmed["id"], 409, verb="DELETE", revision=1)
    check("jobs/" + confirmed["id"], 404, user=second, verb="DELETE", revision=2)
    print(
        "PASS posting ownership, exact spans, duplicate comparison, distinct inputs and pinned estimate"
    )
    return confirmed["id"], result["id"], tailoring(first, second, again)


def profiles(first, second):
    def check(path, status, data=None, user=first, verb=None, revision=None):
        headers = dict(user)
        if revision is not None:
            headers["If-Match"] = f'"{revision}"'
        code, body, _ = call(path, data, headers, verb=verb)
        assert code == status, (path, code, status)
        return body

    check("profile", 401, user={})
    assert check("profile", 200)["revision"] == 0
    check("profile", 422, {**basics(), "owner_id": "foreign"}, verb="PUT")
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(lambda _: call("profile", basics(), first, verb="PUT")[0], range(2))
        )
    assert sorted(results) == [200, 409], results
    assert check("profile", 200, user=second)["facts"] == []
    catalog = check("skills?q=postgres", 200)["items"]
    assert catalog[0]["canonical_name"] == "PostgreSQL"
    cursor = check("skills?limit=1", 200)["next_cursor"]
    assert check("skills?limit=1&cursor=" + cursor, 200)["items"][0]["id"] != cursor
    data = {"skill_id": catalog[0]["id"], "level": 3}
    skill = check("profile/skills", 201, data, revision=1)
    check("profile/skills", 409, data, revision=2)
    plan = check(
        "profile/projects",
        201,
        {"name": "Plan", "status": "proposed", "description": "Design parser"},
        revision=2,
    )
    check("profile/confirm", 422, {"revision": 3, "fact_ids": [plan["id"]]})
    assert check("search", 200, {"query": "parser"})["insufficient"]
    check("profile/confirm", 404, {"revision": 0, "fact_ids": [plan["id"]]}, user=second)
    path = "profile/projects/" + plan["id"]
    check(path, 404, {"revision": 0, "status": "completed"}, second, "PATCH")
    check(path, 404, user=second, verb="DELETE", revision=1)
    check(path, 409, {"revision": 2, "status": "ongoing"}, verb="PATCH")
    check(path, 200, {"revision": 3, "status": "ongoing"}, verb="PATCH")
    education = {
        "institution": "Test U",
        "qualification": "CS",
        "start_date": "2024-04-01",
        "end_date": "2023-04-01",
    }
    check("profile/education", 422, education, revision=4)
    school = check("profile/education", 201, {**education, "end_date": None}, revision=4)
    check(
        "profile/education/" + school["id"],
        422,
        {"revision": 5, "end_date": "2020-01-01"},
        verb="PATCH",
    )
    check(
        "profile/experiences",
        201,
        {
            "employer": "Test",
            "title": "Dev",
            "kind": "internship",
            "start_date": "2024-01-01",
            "description": "Built tests",
        },
        revision=5,
    )
    check("profile/certifications", 201, {"name": "CS", "issuer": "Test"}, revision=6)
    check("profile/achievements", 201, {"description": "Tested a database"}, revision=7)
    snapshot = check("profile/confirm", 201, {"revision": 8, "fact_ids": [plan["id"], skill["id"]]})
    assert snapshot["number"] == 1 and len(snapshot["facts"]) == 2
    assert snapshot["facts"][0]["data"]["status"] == "ongoing"
    job_id, match_id, (draft_path, version, saved) = matching(check, second, snapshot, first)
    track = {"job_id": job_id}
    check("applications", 401, user={})
    check("applications", 404, track, user=second)
    check("applications", 422, {**track, "owner": "other"})
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        replies = list(pool.map(lambda _: call("applications", track, first), range(2)))
    assert sorted(r[0] for r in replies) == [200, 201]
    item = replies[0][1]
    assert replies[1][1] == item and item["status"] == "saved"
    app_path = "applications/" + item["id"]
    assert check("applications", 200, user=second) == []
    check(app_path, 404, user=second)
    change = {"revision": 1, "status": "applied"}
    check(app_path, 404, change, user=second, verb="PATCH")
    check(app_path, 404, user=second, verb="DELETE", revision=1)
    check(app_path, 422, {**change, "revision": True}, verb="PATCH")
    check(app_path, 409, {**change, "status": "offer"}, verb="PATCH")
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        codes = list(pool.map(lambda _: call(app_path, change, first, verb="PATCH")[0], range(2)))
    assert sorted(codes) == [200, 409], codes
    applied = check(app_path, 200)
    assert applied["revision"] == 2 and [e["status"] for e in applied["history"]] == [
        "applied",
        "saved",
    ]
    assert check("applications", 200, track) == applied
    assert check("applications", 200) == [applied]
    check(app_path, 409, verb="DELETE", revision=1)
    check(app_path, 422, verb="DELETE")
    details = {
        "revision": 2,
        "recruiter": "Sam · sam@example.com",
        "notes": "Synthetic follow-up",
        "applied_on": "2026-02-03",
        "follow_up_at": "2026-02-10T09:30:00+05:30",
    }
    check(app_path, 404, details, user=second, verb="PATCH")
    check(app_path, 422, {**details, "notes": "x" * 4001}, verb="PATCH")
    saved_details = check(app_path, 200, details, verb="PATCH")
    assert saved_details["revision"] == 3 and saved_details["history"] == applied["history"]
    assert saved_details["follow_up_at"].startswith("2026-02-10T04:00")
    assert (
        saved_details["applied_on"] == "2026-02-03" and saved_details["notes"] == details["notes"]
    )
    assert check("applications", 200, user=second) == []
    assert check(app_path, 200) == saved_details
    check(app_path, 409, details, verb="PATCH")
    check(app_path, 409, {"revision": 2, "status": "offer"}, verb="PATCH")
    moved = check(app_path, 200, {"revision": 3, "status": "interview"}, verb="PATCH")
    assert moved["recruiter"] == details["recruiter"] and len(moved["history"]) == 3
    empty = {k: None for k in details if k != "revision"}
    cleared = check(app_path, 200, {**empty, "revision": 4}, verb="PATCH")
    assert all(cleared[k] is None for k in empty)
    print("PASS private tracker details, offset, stale edits and clearing")
    choices_path = app_path + "/versions"
    check(choices_path, 401, user={})
    check(choices_path, 404, user=second)
    assert check(choices_path, 200) == [
        {k: saved[k] for k in ("id", "match_id", "number", "created_at")}
    ]
    attach = {"revision": 5, "version_id": saved["id"]}
    check(app_path, 404, attach, user=second, verb="PATCH")
    check(app_path, 422, {"revision": 5}, verb="PATCH")
    check(app_path, 404, {**attach, "version_id": job_id}, verb="PATCH")
    other = check("jobs", 201, {"text": "Title: Another job\nRequired: Postgres"})
    reviewed = check(
        "jobs/" + other["id"] + "/revisions",
        201,
        {"title": "Test analyst", "confirm": True, "requirements": other["requirements"]},
    )
    another = check("applications", 201, {"job_id": reviewed["id"]})
    unrelated = "applications/" + another["id"]
    assert check(unrelated + "/versions", 200) == []
    check(unrelated, 404, {**attach, "revision": 1}, verb="PATCH")
    check_rounds(check, unrelated, app_path, second, first)
    check_practice(check, reviewed, second, first)
    check("jobs/" + reviewed["id"], 204, verb="DELETE", revision=2)
    assert check("interviews", 200) == []
    check(unrelated, 404)
    linked = check(app_path, 200, attach, verb="PATCH")
    assert linked["resume_version"]["id"] == saved["id"] and linked["history"] == cleared["history"]
    assert check("applications", 200) == [linked]
    check(app_path, 409, attach, verb="PATCH")
    detached = check(app_path, 200, {"revision": 6, "version_id": None}, verb="PATCH")
    assert detached["revision"] == 7 and detached["resume_version"] is None
    assert check(version, 200) == saved
    check(app_path, 200, {**attach, "revision": 7}, verb="PATCH")
    retained = check(app_path, 200, {**details, "revision": 8}, verb="PATCH")
    assert retained["resume_version"] == linked["resume_version"]
    paths = "career-recommendations"
    check(paths, 401, user={})
    assert len(check(paths, 200)["paths"]) == 9
    assert check(paths, 200, user=second)["snapshot_id"] is None
    choices = {"snapshot_id": snapshot["id"], "path_ids": ["backend", "analytics"]}
    check(paths, 404, choices, user=second)
    check(paths, 422, {**choices, "owner_id": "forged"})
    check(paths, 422, {**choices, "path_ids": ["backend", "backend"]})
    backend, analytics = check(paths, 200, choices)["paths"]
    assert backend["estimate"] == 20 and analytics["estimate"] == 0
    assert backend["evidence"][2]["fact_id"] == skill["id"]
    print("PASS career comparison, evidence IDs, owner isolation and validation")
    request = {"snapshot_id": snapshot["id"], "path_id": "backend"}
    check("roadmaps", 401, user={})
    check("roadmaps", 404, request, user=second)
    check("roadmaps", 422, {**request, "path_id": "unknown"})
    check("roadmaps", 422, {**request, "tasks": []})
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        replies = list(pool.map(lambda _: call("roadmaps", request, first), range(2)))
    assert sorted(r[0] for r in replies) == [200, 201], [r[0] for r in replies]
    plan = replies[0][1]
    assert plan == replies[1][1] and plan["total"] == 5 and plan["estimated_hours"] == 14
    saved_plan = "roadmaps/" + plan["id"]
    assert check("roadmaps", 200, user=second) == []
    check(saved_plan, 404, user=second)
    task = saved_plan + "/tasks/" + plan["tasks"][0]["id"]
    tick = {"revision": 1, "completed": True}
    check(task, 404, tick, user=second, verb="PATCH")
    check(task, 422, {**tick, "completed": 1}, verb="PATCH")
    check(saved_plan + "/tasks/" + plan["id"], 404, tick, verb="PATCH")
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        codes = list(pool.map(lambda _: call(task, tick, first, verb="PATCH")[0], range(2)))
    assert sorted(codes) == [200, 409], codes
    updated = check(saved_plan, 200)
    assert (
        updated["revision"] == 2 and updated["completed"] == 1 and updated["remaining_hours"] == 12
    )
    assert check("roadmaps", 200)[0]["completed"] == 1
    assert check("roadmaps", 200, request) == updated
    assert check(task, 200, {"completed": False, "revision": 2}, verb="PATCH")["completed"] == 0
    print("PASS private plans, duplicate create, concurrent progress and undo")
    query = {"query": "parser"}
    check("search", 401, query, user={})
    check("search", 422, {**query, "owner_id": "forged"})
    check("search", 422, {"query": " "})
    check("search", 422, {"query": "x" * 161})
    check("search", 422, {**query, "source": "other"})
    assert check("search", 200, query, user=second)["insufficient"]
    assert check("search", 200, {"query": "database"})["insufficient"]
    hits = check("search", 200, query)["results"]
    assert {h["source"] for h in hits} == {"profile", "resume"}
    for hit in hits:
        expected = "Design parser" if hit["source"] == "profile" else saved["sections"][0]["text"]
        assert expected[hit["start"] : hit["end"]] == hit["excerpt"]
        assert "ongoing" in hit["label"] + hit["excerpt"]
    alias = check("search", 200, {"query": "postgresql"})["results"]
    check("search", 422, {"query": "parser", "mode": "remote"})
    for mode in ("semantic", "hybrid"):
        request = {"query": "PostgreSQL", "mode": mode, "source": "profile"}
        assert check("search", 200, request, user=second)["insufficient"]
        reply = check("search", 200, request)
        assert reply["results"][0]["excerpt"] == "PostgreSQL"
        assert all(hit["source"] == "profile" for hit in reply["results"])
        if reply["fallback"]:
            assert reply["mode"] == "lexical-v1"
        else:
            assert reply["mode"] == mode and reply["model_revision"]
        print("PASS private retrieval", mode, reply["mode"])
    assert {h["source"] for h in alias} == {"profile", "job"}
    post = check("jobs/" + job_id, 200)
    job_hit = next(h for h in alias if h["source"] == "job")
    assert post["text"][job_hit["start"] : job_hit["end"]] == job_hit["excerpt"] == "Postgres"
    prompt = {"question": "Is Postgres a confirmed skill?"}
    check("assistant", 401, prompt, user={})
    for invalid in ({"question": " "}, {"question": "x" * 161}, {**prompt, "owner_id": "foreign"}):
        check("assistant", 422, invalid)
    assert check("assistant", 200, prompt, user=second)["citations"] == []
    answer = check("assistant", 200, prompt)
    citation = answer["citations"][0]
    assert citation["source_id"] == skill["id"] and citation["excerpt"] == "PostgreSQL"
    assert check("assistant", 200, {"question": "Which jobs mention PostgreSQL?"})["citations"] == [
        job_hit
    ]
    project = {"question": "Which projects mention parser?"}
    assert "ongoing" in check("assistant", 200, project)["citations"][0]["label"]
    resume_question = {"question": "Which resumes mention parser?"}
    assert check("assistant", 200, resume_question)["citations"][0]["source_id"] == saved["id"]
    assert check("assistant", 200, {"question": "Will I get hired?"})["insufficient"]
    assert check("search", 200, {"query": "search sentinel 6935"})["insufficient"]
    check("profile/confirm", 409, {"revision": 8, "fact_ids": [skill["id"]]})
    changed = check(path, 200, {"revision": 9, "description": "Updated"}, verb="PATCH")
    assert changed["confirmed_at"] is None
    assert check("assistant", 200, project)["insufficient"]
    assert check("search", 200, {**query, "source": "profile"})["insufficient"]
    assert check("search", 200, query)["results"][0]["source_id"] == saved["id"]
    check(draft_path, 409)
    check(draft_path + "/approve", 409, {"revision": 1})
    assert check(version, 200) == saved
    assert check("profile", 200)["latest_snapshot"] == 1
    check(path, 204, verb="DELETE", revision=10)
    check("matches/" + match_id, 404)
    check(draft_path, 404)
    check(version, 404)
    kept = check(app_path, 200)
    assert kept == {**retained, "revision": 10, "resume_version": None}
    assert check(choices_path, 200) == []
    check(app_path, 409, verb="DELETE", revision=9)
    check(app_path, 204, verb="DELETE", revision=10)
    check(app_path, 404)
    assert check("applications", 200) == []
    assert check("jobs/" + job_id, 200)["confirmed"]
    print("PASS tracker owner, duplicate create, transition race, history and removal")
    print("PASS approved resume eligibility, unlink, deletion and retained details")
    check(saved_plan, 404)
    assert check("assistant", 200, resume_question)["insufficient"]
    print("PASS assistant attribution, isolation, abstention and source removal")
    assert check("roadmaps", 200) == []
    check(paths, 404, choices)
    assert check("search", 200, query)["insufficient"]
    print("PASS private search, citations, filters, alias, abstention, edit and cascade")
    check("jobs/" + job_id, 204, verb="DELETE", revision=2)
    profile = check("profile", 200)
    assert profile["latest_snapshot"] is None and len(profile["facts"]) == 5
    assert check("profile", 200, user=second)["revision"] == 0
    print("PASS all career collections, two owners, competing saves, review and source deletion")


def check_rounds(check, route, other, second, first):
    data = {
        "revision": 1,
        "round_id": None,
        "title": "Technical",
        "starts_at": "2032-02-03T09:30:00+05:30",
        "mode": "video",
        "state": "scheduled",
        "notes": "Practice joins",
    }
    check(route, 401, data, user={}, verb="PATCH")
    check(route, 404, data, user=second, verb="PATCH")
    check(route, 422, {**data, "starts_at": "2032-02-03T09:30"}, verb="PATCH")
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: call(route, data, first, verb="PATCH")[0], range(2)))
    assert sorted(results) == [200, 409], results
    (entry,) = check(route, 200)["rounds"]
    assert entry["starts_at"].startswith("2032-02-03T04:00")
    change = {**data, "round_id": entry["id"], "revision": 2}
    check(other, 404, {**change, "revision": 5}, verb="PATCH")
    check(other, 404, {"revision": 5, "remove_round_id": entry["id"]}, verb="PATCH")
    assert check(other, 200)["revision"] == 5
    extra = check(
        route,
        200,
        {
            **data,
            "revision": 2,
            "mode": "phone",
            "title": "Intro",
            "starts_at": "2032-01-02T12:00Z",
        },
        verb="PATCH",
    )
    assert [r["title"] for r in extra["rounds"]] == ["Intro", "Technical"]
    assert len(extra["history"]) == 1 and extra["status"] == "saved"
    check(route, 409, change, verb="PATCH")
    done = check(route, 200, {**change, "revision": 3, "state": "cancelled"}, verb="PATCH")
    assert done["rounds"][1]["state"] == "cancelled"
    removed = check(route, 200, {"revision": 4, "remove_round_id": entry["id"]}, verb="PATCH")
    assert removed["rounds"] == extra["rounds"][:1]
    assert not check("applications", 200, user=second)
    print("PASS interview rounds, ordering, isolation, conflict, rollback and removal")


def check_practice(check, reviewed, second, first):
    config = {"job_id": reviewed["id"], "difficulty": "hard", "category": "mixed"}
    check("interviews", 401, user={})
    check("interviews", 404, config, user=second)
    check("interviews", 422, {**config, "owner_id": "foreign"})
    session = check("interviews", 201, config)
    path = "interviews/" + session["id"]
    submit = path + "/answers"
    items = session["questions"]
    assert len(items) == 4 and items[0]["focus"] == "Postgres"
    assert check("interviews", 200, user=second) == []
    check(path, 404, user=second)
    check(path, 404, user=second, verb="DELETE", revision=1)
    answer = {"question_id": items[0]["id"], "answer": "For example, I tested a query."}
    check(submit, 404, answer, user=second)
    check(submit, 409, {**answer, "question_id": items[1]["id"]})
    check(submit, 404, {**answer, "question_id": reviewed["id"]})
    check(submit, 422, {**answer, "answer": "  "})
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        codes = list(
            pool.map(
                lambda suffix: call(submit, {**answer, "answer": answer["answer"] + suffix}, first)[
                    0
                ],
                [" A", " B"],
            )
        )
    assert sorted(codes) == [200, 409], codes
    saved = check(path, 200)
    assert (
        saved["revision"] == 2
        and saved["plan"]
        and saved["questions"][0]["feedback"][0]["example"] == "For example"
    )
    replay = {**answer, "answer": saved["questions"][0]["answer"]}
    assert check(submit, 200, replay) == saved
    for item in items[1:]:
        saved = check(submit, 200, {**answer, "question_id": item["id"]})
    assert saved["revision"] == 5 and saved["ended_at"] and check(submit, 200, replay) == saved
    history = check("interviews", 200)
    assert len(history) == 1 and "questions" not in history[0] and history[0]["ended_at"]
    check(path, 409, verb="DELETE", revision=1)
    check(path, 204, verb="DELETE", revision=5)
    check(path, 404)
    assert check("interviews", 201, {**config, "category": "hr"})["total"] == 3
    print("PASS practice isolation, concurrency, replay, feedback, completion and deletion")


def preferences(bearer, password):
    initial = call("me", headers=bearer)[1]
    assert initial["revision"] == 1 and initial["settings"] == {
        "theme": "system",
        "locale": "en",
    }
    other = {"email": "second@example.com", "password": secrets.token_urlsafe(24)}
    assert call("auth/register", other)[0] == 201
    status, grant, cookie = call("auth/login", other)
    assert status == 200
    second = {"Authorization": "Bearer " + grant["access_token"]}
    original = call("me", headers=second)[1]
    assert original["id"] != initial["id"]
    assert (
        call("me", {"owner_id": original["id"], "revision": 1, "theme": "dark"}, bearer)[0] == 422
    )
    barrier = Barrier(2)

    def save(theme):
        barrier.wait(timeout=5)
        return call("me", {"theme": theme, "revision": 1}, bearer)

    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        outcomes = list(pool.map(save, ["light", "dark"]))
    assert sorted(item[0] for item in outcomes) == [200, 409]
    winner = next(body for code, body, _ in outcomes if code == 200)
    assert winner["revision"] == 2 and call("me", headers=bearer)[1] == winner
    assert call("me", headers=second)[1] == original
    status, saved, _ = call("me", {"revision": 1, "locale": "en-IN"}, second)
    assert status == 200 and saved["settings"] == {"theme": "system", "locale": "en-IN"}
    assert call("me", headers=bearer)[1] == winner
    profiles(bearer, second)
    documents(bearer, second)
    download = export_account(bearer, second, password, winner)
    headers = {"Cookie": cookie, "X-CSRF-Token": grant["csrf_token"]}
    assert call("auth/logout", headers=headers)[0] == 204
    assert call("me", {"revision": 2, "theme": "dark"}, second)[0] == 401
    print("PASS two owners, concurrent edits, partial updates and revoked writes")
    return download


def run():
    member = {"email": "session@example.com", "password": secrets.token_urlsafe(24)}
    assert call("auth/register", member)[0] == 201
    for bad in (
        {**member, "email": "unknown@example.com"},
        {**member, "password": secrets.token_urlsafe(24)},
    ):
        status, body, cookie = call("auth/login", bad)
        assert status == 401 and not cookie
        assert body["error"]["code"] == "invalid_credentials"
    status, grant, cookie = call("auth/login", member)
    assert status == 200 and cookie.startswith("navigator_refresh=")
    assert call("auth/refresh", headers={"Cookie": cookie})[0] == 403
    headers = {"Cookie": cookie, "X-CSRF-Token": grant["csrf_token"]}
    assert call("auth/csrf", headers=headers)[1]["csrf_token"] == grant["csrf_token"]
    bearer = {"Authorization": "Bearer " + grant["access_token"]}
    assert call("me", headers=bearer)[1]["email"] == member["email"]
    download = preferences(bearer, member["password"])
    barrier = Barrier(2)

    def rotate(_):
        barrier.wait(timeout=5)
        return call("auth/refresh", headers=headers)

    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        outcomes = list(pool.map(rotate, range(2)))
    assert sorted(outcome[0] for outcome in outcomes) == [200, 401]
    _, new, successor = next(o for o in outcomes if o[0] == 200)
    assert successor != cookie
    assert call("me", headers=bearer)[0] == 401
    assert call(download, headers=bearer)[0] == 401
    assert call("me", headers={"Authorization": "Bearer " + new["access_token"]})[0] == 401
    assert call("auth/refresh", headers={**headers, "Cookie": successor})[0] == 401
    print("PASS concurrent refresh, replay revocation and bearer rejection")


def erasure():
    # The harness pauses the worker to prove denial before physical cleanup.
    member = {"email": "erase@example.com", "password": secrets.token_hex(24)}
    assert call("auth/register", member)[0] == 201
    grants = [call("auth/login", member) for _ in range(2)]
    assert all(status == 200 for status, _, _ in grants)
    first, other = [{"Authorization": "Bearer " + g["access_token"]} for _, g, _ in grants]
    assert call("me", {"revision": 1, "theme": "dark"}, other)[0] == 200
    proof = {"password": member["password"], "confirm": True}
    assert call("profile", basics(), first, verb="PUT")[0] == 200
    code, fact, _ = call(
        "profile/achievements",
        {"description": "Disposable achievement"},
        {**first, "If-Match": '"1"'},
    )
    assert code == 201
    assert call("profile/confirm", {"revision": 2, "fact_ids": [fact["id"]]}, first)[0] == 201
    headers = {**first, "If-Match": '"2"'}

    def remove(data=proof, h=headers):
        return call("me", data, h, delete=True)[0]

    assert remove({**proof, "owner_id": secrets.token_hex(16)}) == 422
    assert remove({**proof, "confirm": False}) == 422
    assert remove({**proof, "password": secrets.token_hex(20)}) == 401
    assert remove(h={**first, "If-Match": '"1"'}) == 409
    status, job, _ = call(
        "me/export",
        {"password": member["password"]},
        {**other, "Idempotency-Key": secrets.token_hex(16)},
    )
    assert status == 202 and job["status"] == "queued"
    assert upload(first, secrets.token_hex(16), b"%PDF-pending")[0] == 202
    assert call("jobs", {"text": "Python required"}, first)[0] == 201
    assert remove() == 202
    assert remove() == 401
    for token in (first, other):
        assert call("profile", headers=token)[0] == 401
        assert call("documents", headers=token)[0] == 401
        assert call("me", headers=token)[0] == 401
        assert call("background-jobs/" + job["id"], headers=token)[0] == 401
        assert call("downloads/" + job["id"], headers=token)[0] == 401
    for _, grant, cookie in grants:
        assert (
            call(
                "auth/refresh",
                headers={"Cookie": cookie, "X-CSRF-Token": grant["csrf_token"]},
            )[0]
            == 401
        )
    assert call("auth/login", member)[0] == 401
    print("PASS confirmation, reauthentication, stale revision and immediate multi-session denial")


if __name__ == "__main__":
    import sys

    if "--erasure" in sys.argv:
        erasure()
    else:
        run()
