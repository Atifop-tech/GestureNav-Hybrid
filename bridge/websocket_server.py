"""Local WebSocket bridge. Runs in one background thread; never blocks the caller."""
import asyncio
import json
import logging
import threading
from http import HTTPStatus

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

from config.settings import HOST, PORT

log = logging.getLogger("bridge")
COMMANDS = frozenset({"BACK", "FORWARD"})
REPLACED = 4000


def parse_result(raw):
    """Return (command, ok) for a valid result message, otherwise None."""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or set(data) != {"type", "command", "ok"}:
        return None
    command, ok = data["command"], data["ok"]
    if data["type"] != "result" or not isinstance(command, str):
        return None
    if command not in COMMANDS or not isinstance(ok, bool):
        return None
    return command, ok


def _check_origin(connection, request):
    # Blocks ordinary web pages, which can also reach 127.0.0.1.
    if not request.headers.get("Origin", "").startswith("chrome-extension://"):
        return connection.respond(HTTPStatus.FORBIDDEN, "Forbidden\n")
    return None


class Bridge:
    def __init__(self, port=PORT):
        self.port = port
        self._client = None
        self._loop = None
        self._stop = None
        self._error = None
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()
        if not self._ready.wait(5):
            raise RuntimeError("Bridge did not start within 5 seconds")
        if self._error:
            raise RuntimeError(
                f"Cannot listen on {HOST}:{self.port}. Is another controller running? "
                f"({self._error})")

    def stop(self):
        if self._thread.is_alive():
            self._loop.call_soon_threadsafe(self._stop.set)
            self._thread.join(5)

    def send(self, command):
        """Send now or drop. Commands are never queued for later."""
        if command not in COMMANDS:
            raise ValueError(f"Unknown command: {command!r}")
        client = self._client
        if client is None or not self._thread.is_alive():
            return False
        asyncio.run_coroutine_threadsafe(self._send(client, command), self._loop)
        return True

    async def _send(self, client, command):
        try:
            await client.send(json.dumps({"type": "command", "command": command}))
        except ConnectionClosed:
            log.warning("%s dropped: extension disconnected", command)

    def _run(self):
        try:
            asyncio.run(self._main())
        except OSError as error:
            self._error = error
        finally:
            self._ready.set()

    async def _main(self):
        self._loop = asyncio.get_running_loop()
        self._stop = asyncio.Event()
        async with serve(self._handle, HOST, self.port, process_request=_check_origin,
                         max_size=256, max_queue=4) as server:
            self.port = server.sockets[0].getsockname()[1]
            self._ready.set()
            await self._stop.wait()

    async def _handle(self, websocket):
        old, self._client = self._client, websocket
        if old:  # newest panel wins, so one gesture cannot navigate twice
            await old.close(REPLACED, "replaced")
        log.info("Extension connected")
        try:
            async for raw in websocket:
                result = parse_result(raw)
                if result is None:
                    await websocket.close(1008, "invalid message")
                    break
                log.info("%s %s", result[0], "done" if result[1] else "failed in Chrome")
        except ConnectionClosed:
            pass
        finally:
            if self._client is websocket:
                self._client = None
                log.info("Extension disconnected")
