"""Exercise real PostgreSQL in a new, isolated Compose project on a local engine."""

import base64
import json
import os
import runpy
import secrets
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "packages/api-contracts/probes.json").read_text())
PROJECT = "navigator-check-" + secrets.token_hex(6)
ENV = {
    **os.environ,
    **{
        k: secrets.token_hex(32)
        for k in (
            "POSTGRES_PASSWORD",
            "MIGRATION_PASSWORD",
            "APP_PASSWORD",
            "WORKER_PASSWORD",
            "ACCESS_KEY",
            "CSRF_KEY",
        )
    },
}
ENV["COMPOSE_PROJECT_NAME"] = PROJECT
ENV["WEB_PORT"] = "13210"
ENV["NAVIGATOR_LOCAL_MODEL"] = ""
ENV["EXPECT_MINILM"] = "1" if (ROOT / ".tools/minilm/model_quint8_avx2.onnx").is_file() else "0"


def compose(*args, capture=False):
    result = subprocess.run(
        ["docker", "compose", "-f", "docker-compose.yml", "-p", PROJECT, *args],
        cwd=ROOT,
        env=ENV,
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else None,
    )
    return (result.stdout or "").strip()


def sql(query):
    return compose(
        "exec",
        "-T",
        "db",
        "psql",
        "-U",
        "postgres",
        "-d",
        "navigator",
        "-At",
        "-v",
        "ON_ERROR_STOP=1",
        "-c",
        query,
        capture=True,
    )


def probe(name, code, fixture):
    script = f"""
import http.client, json, time
start = time.monotonic()
client = http.client.HTTPConnection('localhost', 8000, timeout=3)
client.request('GET','/api/v1/health/{name}')
response = client.getresponse()
body = json.loads(response.read())
assert response.status == {code} and body == {CASES[fixture]!r}, (response.status, body)
assert response.getheader('cache-control') == 'no-store'
elapsed = time.monotonic()-start
assert elapsed < 2, elapsed
print('{fixture}',response.status,round(elapsed,3),'seconds')
"""
    compose("exec", "-T", "api", "python", "-c", script)


def registration():
    script = """
import concurrent.futures, http.client, json, secrets
from uuid import UUID
from threading import Barrier

sync = Barrier(2)
def post(email):
    payload = json.dumps({"email":email, "password":secrets.token_urlsafe(24)})
    client = http.client.HTTPConnection("localhost",8000, timeout=12)
    sync.wait(timeout=10)
    client.request("POST","/api/v1/auth/register",payload,{
        "Content-Type":"application/json","Origin":"http://127.0.0.1:13210"})
    response=client.getresponse()
    body=json.loads(response.read())
    assert "password" not in str(body)
    if response.status==201:
        assert set(body)=={"id","email"} and body["email"]=="race@example.com"
        UUID(body["id"])
    elif response.status==409:
        assert body["error"]["code"]=="registration_conflict"
    return response.status
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    results=sorted(pool.map(post,[" Race@Example.com ","race@example.com"]))
assert results==[201,409], results
print("Concurrent registration",results)
"""
    compose("exec", "-T", "api", "python", "-c", script)
    assert (
        sql("""SELECT count(*) FROM users WHERE email_key='race@example.com'
                  AND password_hash LIKE '$argon2id$%' AND role='member' AND state='active'""")
        == "1"
    )
    for privilege in ("SELECT", "UPDATE", "DELETE"):
        assert sql(f"SELECT has_table_privilege('navigator_app','users','{privilege}')") == "f"
    assert sql("SELECT has_column_privilege('navigator_app','users','role','INSERT')") == "f"


def credentials():
    # SET ROLE exercises the same RLS and execution grants as the application.
    def lookup(address):
        return sql(
            f"SET ROLE navigator_app; SELECT count(*) FROM public.login_credential('{address}')"
        ).splitlines()[-1]

    assert lookup("race@example.com") == "1"
    assert lookup("missing@example.com") == "0"
    assert lookup("%") == "0"
    for state in ("disabled", "deleting"):
        sql(f"UPDATE users SET state='{state}' WHERE email_key='race@example.com'")
        assert lookup("race@example.com") == "0"
    sql("UPDATE users SET state='active' WHERE email_key='race@example.com'")
    assert lookup("race@example.com") == "1"
    assert sql("SELECT has_any_column_privilege('navigator_app','users','SELECT')") == "f"
    print("PASS active-only credential lookup and denied direct reads")


def session_replay():
    compose("cp", "tests/integration/session_scenario.py", "api:/tmp/session_scenario.py")
    compose("cp", "apps/backend/tests/resume_samples.py", "api:/tmp/resume_samples.py")
    compose("exec", "-T", "api", "python", "/tmp/session_scenario.py")
    assert sql("SELECT count(*) FROM sessions WHERE revoked_at IS NOT NULL") == "2"
    assert sql("SELECT count(*) FROM account_settings WHERE revision=2") == "2"
    assert sql("SELECT count(*) FROM refresh_tokens WHERE used_at IS NOT NULL") == "1"
    assert sql("SELECT count(*) FROM background_jobs") == "1"
    assert sql("SELECT has_function_privilege('navigator_app','claim_export()','EXECUTE')") == "f"
    assert (
        sql("SELECT has_function_privilege('navigator_worker','login_credential(text)','EXECUTE')")
        == "f"
    )
    assert sql("SELECT has_table_privilege('navigator_worker','background_jobs','SELECT')") == "f"
    sql((ROOT / "tests/integration/leases.sql").read_text())
    sql((ROOT / "tests/integration/document_leases.sql").read_text())
    print("PASS document retry delay, expired lease, exhausted attempts and pending removal")
    print("PASS retry, stale lease fencing, revision cancellation, expiry and sweeping")
    for table in ("sessions", "refresh_tokens", "account_settings", "background_jobs"):
        assert sql(f"SELECT has_table_privilege('navigator_app','{table}','SELECT')") == "f"


def reset_api_budget():
    # Separate groups of synthetic accounts without relaxing the runtime throttle.
    compose("restart", "api")
    compose("up", "-d", "--no-deps", "--wait", "api")


def wait_for_cleanup(expected):
    for _ in range(20):
        if sql("SELECT count(*) FROM erasure_markers") == str(expected):
            break
        time.sleep(0.5)
    assert sql("SELECT count(*) FROM erasure_markers") == str(expected)
    assert sql("SELECT count(*) FROM users WHERE state='deleting'") == "0"


def deletion():
    compose("stop", "worker")
    reset_api_budget()
    compose("cp", "tests/integration/session_scenario.py", "api:/tmp/session_scenario.py")
    compose("exec", "-T", "api", "python", "/tmp/session_scenario.py", "--erasure")
    sql((ROOT / "tests/integration/erasure.sql").read_text())
    compose("start", "worker")
    wait_for_cleanup(1)
    assert sql("SELECT count(*) FROM users") == "3"
    assert sql("SELECT count(*) FROM users WHERE email_key='erase@example.com'") == "0"
    for table, count in (
        ("sessions", 2),
        ("account_settings", 2),
        ("background_jobs", 1),
        ("refresh_tokens", 3),
    ):
        assert sql(f"SELECT count(*) FROM {table}") == str(count)
    print("PASS deferred cleanup, recovery, cascade, retention and other-owner isolation")


def run():
    compose("build", "api")
    compose("run", "--rm", "migrate", "alembic", "upgrade", "0001_baseline")
    assert sql("SELECT version_num FROM alembic_version") == "0001_baseline"
    compose("up", "-d", "--build", "--wait", "--wait-timeout", "90", "api", "worker")
    compose("run", "--rm", "--no-deps", "migrate")
    assert sql("SELECT version_num FROM alembic_version") == "0018_practice"
    compose(
        "exec",
        "-T",
        "parser",
        "python",
        "-c",
        """import os,socket
assert os.getuid()==10001 and [name for _,name in socket.if_nameindex()]==['lo']
assert not any(k.endswith(('_PASSWORD','_KEY')) and k!='GPG_KEY' for k in os.environ)
assert os.statvfs('/').f_flag & os.ST_RDONLY
assert os.listdir('/run/intake')==['parser.sock']
""",
    )
    registration()
    credentials()
    assert sql("SELECT has_schema_privilege('navigator_app','public','CREATE')") == "f"
    assert sql("SELECT has_table_privilege('navigator_app','alembic_version','UPDATE')") == "f"
    probe("ready", 200, "ready")
    # Simulate an older release in the isolated fixture. No application schema is modified.
    sql("UPDATE alembic_version SET version_num = 'older_fixture'")
    probe("ready", 503, "schemaBehind")
    sql("UPDATE alembic_version SET version_num = '0018_practice'")
    compose("stop", "db")
    probe("live", 200, "live")
    probe("ready", 503, "databaseDown")
    compose("up", "-d", "--wait", "--wait-timeout", "60", "db")
    assert sql("SELECT version_num FROM alembic_version") == "0018_practice"
    assert sql("SELECT count(*) FROM users") == "1"
    probe("ready", 200, "ready")
    session_replay()
    assert sql("SET ROLE navigator_app; SELECT count(*) FROM profile_facts").splitlines()[-1] == "0"
    deletion()
    assert sql("SELECT count(*) FROM job_descriptions") == "0"
    assert sql("SELECT count(*) FROM match_analyses") == "0"
    assert sql("SELECT count(*) FROM documents") == "3"
    assert sql("SELECT count(*) FROM documents WHERE state='failed' AND content IS NULL") == "1"
    assert sql("SET ROLE navigator_app; SELECT count(id) FROM documents").splitlines()[-1] == "0"
    assert sql("SELECT has_table_privilege('navigator_worker','documents','SELECT')") == "f"
    assert sql("SELECT has_column_privilege('navigator_app','documents','content','SELECT')") == "f"
    assert sql("SELECT count(*) FROM profiles") == "1"
    assert sql("SELECT count(*) FROM profile_facts") == "5"
    assert sql("SELECT count(*) FROM profile_snapshots") == "0"
    assert sql("SELECT count(*) FROM learning_tasks") == "0"
    assert sql("SELECT count(*) FROM application_events") == "0"
    assert sql("SELECT has_table_privilege('navigator_worker','job_applications','SELECT')") == "f"
    assert sql("SELECT has_table_privilege('navigator_worker','interview_rounds','SELECT')") == "f"
    assert (
        sql("SELECT has_table_privilege('navigator_worker','interview_sessions','SELECT')") == "f"
    )
    assert sql("SELECT count(*) FROM interview_sessions") == "0"
    assert sql("SELECT count(*) FROM interview_rounds") == "0"
    assert sql("SELECT has_table_privilege('navigator_app','application_events','UPDATE')") == "f"
    assert sql("SELECT count(*) FROM learning_roadmaps") == "0"
    assert sql("SELECT has_table_privilege('navigator_worker','learning_tasks','SELECT')") == "f"
    if "--browser" in sys.argv:
        samples = runpy.run_path(str(ROOT / "apps/backend/tests/resume_samples.py"))
        ENV["SYNTHETIC_RESUME"] = base64.b64encode(samples["sample_pdf"]()).decode()
        compose("up", "-d", "--build", "--wait", "--wait-timeout", "100", "web")
        for viewport in ("desktop", "mobile"):
            reset_api_budget()
            subprocess.run(
                [
                    "node",
                    "node_modules/@playwright/test/cli.js",
                    "test",
                    "--project",
                    viewport,
                    "--output",
                    "test-results/" + viewport,
                ],
                cwd=ROOT / "apps/frontend",
                env={**ENV, "DISPOSABLE_REGISTRATION": "1"},
                check=True,
            )
        wait_for_cleanup(3)
        assert sql("SELECT count(*) FROM users") == "9"
        assert sql("SELECT count(*) FROM profiles") == "3"
        assert sql("SELECT count(*) FROM profile_snapshots") == "2"
        assert sql("SELECT count(*) FROM learning_roadmaps") == "2"
        assert sql("SELECT count(*) FROM job_applications") == "0"
        assert sql("SELECT count(*) FROM interview_rounds") == "0"
        assert sql("SELECT count(*) FROM interview_sessions") == "0"
        assert sql("SELECT count(*) FROM application_events") == "0"
        assert sql("SELECT count(*) FROM learning_tasks WHERE completed_at IS NOT NULL") == "2"
        assert (
            sql("SET ROLE navigator_app; SELECT count(*) FROM learning_roadmaps").splitlines()[-1]
            == "0"
        )
        assert sql("SELECT count(*) FROM match_analyses") == "0"
        assert sql("SELECT count(*) FROM change_sets") == "0"
        assert sql("SELECT count(*) FROM resume_versions") == "0"
        assert sql("SELECT count(*) FROM pdf_jobs") == "0"
        assert sql("SELECT count(*) FROM job_descriptions") == "4"
        assert sql("SELECT count(*) FROM documents") == "3"
        assert sql("SELECT count(*) FROM sessions WHERE revoked_at IS NULL") == "0"
    logs = compose("logs", capture=True)
    assert all(
        value not in logs.lower()
        for value in (
            "@example.com",
            "$argon2id$",
            "profile sentinel 8931",
            "document sentinel 4093",
            "posting sentinel 1914",
            "search sentinel 6935",
            "synthetic.pdf",
        )
    )
    assert not any(
        ENV[key] in logs
        for key in (
            "APP_PASSWORD",
            "WORKER_PASSWORD",
            "MIGRATION_PASSWORD",
            "POSTGRES_PASSWORD",
            "ACCESS_KEY",
            "CSRF_KEY",
        )
    )
    print("PASS migrations, registration, role privileges, persistence, recovery and log checks")


if __name__ == "__main__":
    try:
        run()
    finally:
        # Only this run's randomly named resources and synthetic database.
        compose("down", "--volumes")
