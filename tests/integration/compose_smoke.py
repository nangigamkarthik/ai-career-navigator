"""Exercise real PostgreSQL in a new, isolated Compose project on a local engine."""

import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "packages/api-contracts/probes.json").read_text())
PROJECT = "navigator-check-" + secrets.token_hex(6)
ENV = {
    **os.environ,
    **{
        k: secrets.token_hex(32)
        for k in ("POSTGRES_PASSWORD", "MIGRATION_PASSWORD", "APP_PASSWORD")
    },
}
ENV["COMPOSE_PROJECT_NAME"] = PROJECT
ENV["WEB_PORT"] = "13210"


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
        assert (
            sql(f"SELECT has_table_privilege('navigator_app','users','{privilege}')")
            == "f"
        )
    assert (
        sql("SELECT has_column_privilege('navigator_app','users','role','INSERT')")
        == "f"
    )


def run():
    compose("build", "api")
    compose("run", "--rm", "migrate", "alembic", "upgrade", "0001_baseline")
    assert sql("SELECT version_num FROM alembic_version") == "0001_baseline"
    compose("up", "-d", "--build", "--wait", "--wait-timeout", "90", "api")
    compose("run", "--rm", "--no-deps", "migrate")
    assert sql("SELECT version_num FROM alembic_version") == "0002_users"
    registration()
    assert sql("SELECT has_schema_privilege('navigator_app','public','CREATE')") == "f"
    assert (
        sql("SELECT has_table_privilege('navigator_app','alembic_version','UPDATE')")
        == "f"
    )
    probe("ready", 200, "ready")
    # Simulate an older release in the isolated fixture. No application schema is modified.
    sql("UPDATE alembic_version SET version_num = 'older_fixture'")
    probe("ready", 503, "schemaBehind")
    sql("UPDATE alembic_version SET version_num = '0002_users'")
    compose("stop", "db")
    probe("live", 200, "live")
    probe("ready", 503, "databaseDown")
    compose("up", "-d", "--wait", "--wait-timeout", "60", "db")
    assert sql("SELECT version_num FROM alembic_version") == "0002_users"
    assert sql("SELECT count(*) FROM users") == "1"
    probe("ready", 200, "ready")
    if "--browser" in sys.argv:
        compose("up", "-d", "--build", "--wait", "--wait-timeout", "100", "web")
        subprocess.run(
            ["node", "node_modules/@playwright/test/cli.js", "test"],
            cwd=ROOT / "apps/frontend",
            env={**ENV, "DISPOSABLE_REGISTRATION": "1"},
            check=True,
        )
        assert sql("SELECT count(*) FROM users") == "3"
    logs = compose("logs", capture=True)
    assert all(value not in logs.lower() for value in ("@example.com", "$argon2id$"))
    assert not any(
        ENV[key] in logs
        for key in ("APP_PASSWORD", "MIGRATION_PASSWORD", "POSTGRES_PASSWORD")
    )
    print(
        "PASS migrations, registration, role privileges, persistence, recovery and log checks"
    )


if __name__ == "__main__":
    try:
        run()
    finally:
        # Only this run's randomly named resources and synthetic database.
        compose("down", "--volumes")
