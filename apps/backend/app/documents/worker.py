import asyncio
import socket

from sqlalchemy import text

from app.documents.schemas import MAX_REPLY, SOCKET, Extraction


def exchange(data: bytes):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as channel:
        channel.settimeout(10)
        channel.connect(SOCKET)
        channel.sendall(data)
        channel.shutdown(socket.SHUT_WR)
        with channel.makefile("rb") as stream:
            return stream.read(MAX_REPLY + 1)


def parse(data: bytes):
    reply = exchange(data)
    if reply == b"invalid":
        return "invalid_document", None
    if not reply or len(reply) > MAX_REPLY:
        raise ValueError("No valid parser result")
    return None, Extraction.model_validate_json(reply).model_dump_json()


async def process_document(engine):
    async with engine.begin() as db:
        row = (await db.execute(text("SELECT * FROM public.claim_document()"))).one_or_none()
    if row is None:
        return False
    try:
        error, payload = await asyncio.to_thread(parse, row.content)
    except (OSError, ValueError):
        error, payload = "parser_unavailable", None
    async with engine.begin() as db:
        await db.execute(
            text("SELECT public.finish_document(:id,:owner,:lease,:error,CAST(:data AS jsonb))"),
            dict(id=row.id, owner=row.owner_id, lease=row.lease, error=error, data=payload),
        )
    return True
