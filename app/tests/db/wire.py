"""Counts database round trips at the socket: a TCP proxy in front of the test server that records each burst a client
sends after the server last spoke. The client then waits for the answer, so one burst is one round trip, whatever the
driver hides (BEGIN, COMMIT, the pool's check). A burst is recorded before it is forwarded, so every round trip of a
request is recorded by the time its response arrives.

Two kinds of burst are not counted: a Terminate, which waits for nothing, and a statement's one-time prepare on a
connection (psycopg prepares a statement on its fifth use there), which a pooled connection pays once, not per request."""
import socket
import struct
import threading
from collections.abc import Generator
from contextlib import contextmanager

from psycopg.conninfo import conninfo_to_dict, make_conninfo


def _messages(burst: bytes) -> list[tuple[str, str]]:
    """The burst's frontend messages: each one's type, with the SQL of a simple query or a parse."""
    out: list[tuple[str, str]] = []
    i = 0
    while i + 5 <= len(burst):
        kind = chr(burst[i])
        (n,) = struct.unpack("!I", burst[i + 1:i + 5])
        body = burst[i + 5:i + 1 + n]
        sql = body.split(b"\0")[0 if kind == "Q" else 1] if kind in "QP" else b""
        out.append((kind, " ".join(sql.decode(errors="replace").split())[:60]))
        i += 1 + n
    return out


def _counted(messages: list[tuple[str, str]]) -> bool:
    kinds = {k for k, _ in messages}
    return bool(kinds) and kinds != {"X"} and not ("P" in kinds and kinds <= {"P", "D", "S"})


def _label(messages: list[tuple[str, str]]) -> str:
    return " ".join(k + (":" + sql if sql else "") for k, sql in messages)


class Wire:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._bursts: list[list[tuple[str, str]]] = []

    def take(self) -> list[str]:
        """The round trips since the last take, each labelled by what the client sent."""
        with self._lock:
            got, self._bursts = self._bursts, []
        return [_label(b) for b in got if _counted(b)]

    def pipe(self, client: socket.socket, target: tuple[str, int]) -> None:
        server = socket.create_connection(target)
        spoke = {"server": True, "started": False}

        def forward(src: socket.socket, dst: socket.socket, from_client: bool) -> None:
            try:
                while data := src.recv(65536):
                    with self._lock:
                        if from_client and spoke["server"] and spoke["started"]:
                            self._bursts.append(_messages(data))
                        spoke["server"], spoke["started"] = not from_client, spoke["started"] or from_client
                    dst.sendall(data)
            except OSError:
                pass
            finally:
                try:
                    dst.shutdown(socket.SHUT_WR)
                except OSError:
                    pass

        threading.Thread(target=forward, args=(client, server, True), daemon=True).start()
        threading.Thread(target=forward, args=(server, client, False), daemon=True).start()


@contextmanager
def wired(url: str) -> Generator[tuple[Wire, str]]:
    """A Wire in front of the server `url` names, and the URL that reaches it through the Wire. A connection's startup
    and authentication are not recorded."""
    info = conninfo_to_dict(url)
    target = (str(info.get("host") or "127.0.0.1"), int(info.get("port") or 5432))
    wire = Wire()
    listener = socket.create_server(("127.0.0.1", 0))

    def accept() -> None:
        try:
            while True:
                wire.pipe(listener.accept()[0], target)
        except OSError:
            pass

    threading.Thread(target=accept, daemon=True).start()
    try:
        yield wire, make_conninfo(url, host="127.0.0.1", port=str(listener.getsockname()[1]))
    finally:
        listener.close()
