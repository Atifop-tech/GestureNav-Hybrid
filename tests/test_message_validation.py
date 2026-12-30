import json

import pytest
from websockets.exceptions import InvalidStatus
from websockets.sync.client import connect

from bridge.websocket_server import Bridge, parse_result

EXT = "chrome-extension://abc"


def test_validation():
    good = {"type": "result", "command": "BACK", "ok": True}
    assert parse_result(json.dumps(good)) == ("BACK", True)
    for bad in ["x", "[]", b"\xff", json.dumps({**good, "command": "RUN"}),
                json.dumps({**good, "command": []}), json.dumps({**good, "ok": 1}),
                json.dumps({**good, "extra": 1})]:
        assert parse_result(bad) is None


def test_bridge():
    bridge = Bridge(port=0)
    bridge.start()
    url = f"ws://127.0.0.1:{bridge.port}"
    try:
        assert bridge.send("BACK") is False
        with pytest.raises(InvalidStatus):
            connect(url, origin="https://example.com")
        with connect(url, origin=EXT) as client:
            client.ping().wait(2)
            assert bridge.send("FORWARD")
            assert json.loads(client.recv(timeout=2))["command"] == "FORWARD"
        with pytest.raises(RuntimeError):
            Bridge(port=bridge.port).start()
    finally:
        bridge.stop()
