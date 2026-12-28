"""Private Unix socket. Each request gets a new bounded child, no metadata or credentials."""

import os
import resource
import socketserver
import subprocess
import sys
from pathlib import Path

from app.documents.schemas import MAX_BYTES, MAX_REPLY, SOCKET


def limit():
    resource.setrlimit(resource.RLIMIT_CPU, (4, 5))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NPROC, (1, 1))


class Handler(socketserver.StreamRequestHandler):
    timeout = 10

    def handle(self):
        try:
            data = self.rfile.read(MAX_BYTES + 1)
            if not 0 < len(data) <= MAX_BYTES:
                return
            module = "app.documents.parse"
            if data.startswith(b"RENDER\0"):
                module = "app.tailoring.pdf"
                data = data[7:]
            child = subprocess.run(
                [sys.executable, "-B", "-m", module],
                input=data,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=7,
                env={},
                preexec_fn=limit,
            )
            if child.returncode == 2:
                self.wfile.write(b"invalid")
            elif child.returncode == 0 and 0 < len(child.stdout) <= MAX_REPLY:
                self.wfile.write(child.stdout)
        except (OSError, subprocess.SubprocessError):
            return


if __name__ == "__main__":
    os.umask(0o077)
    Path(SOCKET).unlink(missing_ok=True)
    with socketserver.UnixStreamServer(SOCKET, Handler) as server:
        server.serve_forever()
