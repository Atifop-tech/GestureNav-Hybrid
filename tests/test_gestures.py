from unittest.mock import MagicMock

from gestures import Engine, classify
from mouse import Mouse, map_to_screen


def hand(fingers="", pinch=False, thumb_up=False, dy=0.0):
    p = [(0.5, 0.8)] * 21
    for name, base, x in zip("imrl", (5, 9, 13, 17), (0.45, 0.5, 0.55, 0.6)):
        ys = (0.6, 0.5, 0.45, 0.4) if name in fingers else (0.6, 0.55, 0.62, 0.68)
        p[base:base + 4] = [(x, y) for y in ys]
    p[1:5] = [(0.45, 0.75), (0.42, 0.7), (0.43, 0.67), (0.46, 0.63)]
    if thumb_up:
        p[2:5] = [(0.38, 0.65), (0.37, 0.55), (0.36, 0.45)]
    if pinch:
        p[8], p[4] = (0.42, 0.55), (0.43, 0.56)
    return [(x, y + dy) for x, y in p]


def make():
    api = MagicMock()
    api.size.return_value = (1920, 1080)
    api.position.return_value = (500, 500)
    sent = []
    return Engine(Mouse(api), sent.append), api, sent


def feed(engine, hands, start, seconds):
    for i in range(int(seconds * 50) + 1):
        engine.update(hands, start + i / 50)


def test_classify():
    for args, name in [({}, "FIST"), ({"thumb_up": True}, "THUMBS_UP"),
                       ({"pinch": True}, "PINCH"), ({"fingers": "i"}, "POINTING"),
                       ({"fingers": "im"}, "VICTORY"), ({"fingers": "imrl"}, "OPEN_PALM")]:
        assert classify(hand(**args)) == name


def test_mapping_clamps():
    assert map_to_screen(0, 0, 1920, 1080) == (2, 2)
    assert map_to_screen(1, 1, 1920, 1080) == (1917, 1077)


def test_pinch_and_lost_hand():
    engine, api, _ = make()
    feed(engine, [hand(pinch=True)], 0, 0.3)
    feed(engine, [hand("i")], 1, 0.05)
    api.mouseUp.assert_not_called()
    feed(engine, [], 2, 0.3)
    assert api.mouseDown.call_count == api.mouseUp.call_count == 1


def test_pause_resume():
    engine, api, _ = make()
    feed(engine, [hand(pinch=True)], 0, 0.3)
    feed(engine, [hand(), hand()], 1, 0.7)
    assert engine.paused and not engine.mouse.held
    feed(engine, [hand(thumb_up=True)] * 2, 3, 0.7)
    assert not engine.paused


def test_swipe_directions_and_return_stroke():
    engine, _, sent = make()
    feed(engine, [hand("im")], 0, 0.6)
    assert sent == []
    feed(engine, [hand("im", dy=-0.2)], 0.62, 0.3)
    feed(engine, [hand("im")], 1.0, 1.5)  # returning must not navigate
    assert sent == ["FORWARD"]
    feed(engine, [hand("im", dy=0.18)], 2.52, 0.2)
    assert sent == ["FORWARD", "BACK"]


def test_swipe_survives_blur_mid_motion():
    engine, _, sent = make()
    feed(engine, [hand("im")], 0, 0.6)
    feed(engine, [hand("i", dy=-0.07)], 0.62, 0.14)  # ring of blurred frames
    feed(engine, [hand("im", dy=-0.18)], 0.78, 0.2)
    assert len(sent) == 1
