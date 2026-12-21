"""Exercise real PostgreSQL in a new, isolated Compose project on a local engine."""

import json
import os
import secrets
import subprocess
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


def run():
    compose("up", "-d", "--build", "--wait", "--wait-timeout", "90", "api")
    compose("run", "--rm", "--no-deps", "migrate")
    assert sql("SELECT version_num FROM alembic_version") == "0001_baseline"
    assert sql("SELECT has_schema_privilege('navigator_app','public','CREATE')") == "f"
    assert (
        sql("SELECT has_table_privilege('navigator_app','alembic_version','UPDATE')")
        == "f"
    )
    probe("ready", 200, "ready")
    # Simulate an older release in the isolated fixture. No application schema is modified.
    sql("UPDATE alembic_version SET version_num = 'older_fixture'")
    probe("ready", 503, "schemaBehind")
    sql("UPDATE alembic_version SET version_num = '0001_baseline'")
    compose("stop", "db")
    probe("live", 200, "live")
    probe("ready", 503, "databaseDown")
    compose("up", "-d", "--wait", "--wait-timeout", "60", "db")
    assert sql("SELECT version_num FROM alembic_version") == "0001_baseline"
    probe("ready", 200, "ready")
    logs = compose("logs", "api", "db", "migrate", capture=True)
    assert not any(
        ENV[key] in logs
        for key in ("APP_PASSWORD", "MIGRATION_PASSWORD", "POSTGRES_PASSWORD")
    )
    print("PASS migrations, role privileges, persistence, recovery and log checks")


if __name__ == "__main__":
    try:
        run()
    finally:
        # Only this run's randomly named resources and synthetic database.
        compose("down", "--volumes")
