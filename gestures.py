"""Gesture classification and the state machine that turns gestures into actions."""
from math import dist

from config import settings as S
from mouse import map_to_screen


def classify(hand, aspect=4 / 3, pinching=False):
    """hand: 21 (x, y) landmarks, normalised to the frame."""
    p = [(x * aspect, y) for x, y in hand]
    palm = max(dist(p[0], p[9]), 1e-6)
    fingers = tuple(dist(p[0], p[tip]) > dist(p[0], p[tip - 2]) * 1.15
                    for tip in (8, 12, 16, 20))
    limit = S.PINCH_OFF if pinching else S.PINCH_ON
    # The reach test separates a pinch from a fist.
    if dist(p[4], p[8]) / palm < limit and dist(p[0], p[8]) / palm > 1.15:
        return "PINCH"
    if not any(fingers):
        thumb_away = dist(p[4], p[5]) > 0.6 * palm
        thumb_up = p[4][1] < p[3][1] < p[2][1] and p[4][1] < p[5][1] - 0.3 * palm
        if thumb_away and thumb_up:
            return "THUMBS_UP"
        return "UNKNOWN" if thumb_away else "FIST"
    return {(True, False, False, False): "POINTING",
            (True, True, False, False): "VICTORY",
            (True, True, True, True): "OPEN_PALM"}.get(fingers, "UNKNOWN")


class Engine:
    def __init__(self, mouse, send):
        self.mouse, self.send = mouse, send
        self.paused = False
        self.last_swipe = float("-inf")
        self.reset()

    def reset(self):
        """Release the button and forget all motion history."""
        self.mouse.release()
        self.state = self.candidate = "NONE"
        self.since = 0.0
        self.two_name, self.two_since = None, 0.0
        self.lost_since = None
        self._clear_motion()

    def _clear_motion(self):
        self.anchor = self.start = self.scroll_y = None
        self.dragging = self.armed = False
        self.track = []
        self.v_start = self.v_seen = 0.0
        self.note = ""

    def set_paused(self, paused):
        self.reset()
        self.paused = paused

    def update(self, hands, now, aspect=4 / 3):
        """Process one frame and return a status label."""
        if len(hands) >= 2:
            self._two_hands(hands, now, aspect)
        else:
            self.two_name = None
            if not self.paused:
                self._one_hand(hands, now, aspect)
        return "PAUSED" if self.paused else f"{self.state} {self.note}".strip()

    def _two_hands(self, hands, now, aspect):
        self.mouse.release()  # no one-hand actions while two hands are visible
        self._clear_motion()
        self.state = self.candidate = "NONE"
        names = {classify(h, aspect) for h in hands[:2]}
        name = names.pop() if len(names) == 1 else None
        if name != self.two_name:
            self.two_name, self.two_since = name, now
        elif now - self.two_since >= S.TWO_HAND_HOLD:
            if name == "FIST":
                self.paused = True
            elif name == "THUMBS_UP":
                self.paused = False

    def _one_hand(self, hands, now, aspect):
        if not hands:
            if self.lost_since is None:
                self.lost_since = now
            elif now - self.lost_since >= (
                    S.SWIPE_GRACE if self.state == "VICTORY" else S.RELEASE_DELAY):
                self.reset()
            return
        self.lost_since = None
        hand = hands[0]
        raw = classify(hand, aspect, self.state == "PINCH")
        if self.state == "VICTORY":
            if raw == "VICTORY":
                self.v_seen = now
            if now - self.v_seen <= S.SWIPE_GRACE:  # fast motion blurs the fingers
                self._swipe(hand[9][1], now)
                return
        if raw != self.candidate:
            self.candidate, self.since = raw, now
        if raw != self.state:
            delay = S.RELEASE_DELAY if self.state == "PINCH" else S.DEBOUNCE
            if now - self.since < delay:
                return  # pointer stays still while a gesture is changing
            self.mouse.release()
            self._clear_motion()
            self.state = raw
            if raw == "VICTORY":
                self.v_start = self.v_seen = now
        if raw == "POINTING":
            self.mouse.move(*map_to_screen(*hand[8], self.mouse.width, self.mouse.height))
        elif raw == "PINCH":
            self._pinch(hand[5])
        elif raw == "OPEN_PALM":
            self._scroll(hand[0][1])
        elif raw == "VICTORY":
            self._swipe(hand[9][1], now)

    def _pinch(self, point):
        if self.anchor is None:
            self.anchor, self.start = point, self.mouse.position()
            self.mouse.press()
        elif not self.dragging:
            if dist(point, self.anchor) > S.DRAG_DEADZONE:
                self.dragging, self.anchor = True, point
        else:
            gain = 1 / (1 - 2 * S.MARGIN)
            self.mouse.move(
                self.start[0] + (point[0] - self.anchor[0]) * gain * self.mouse.width,
                self.start[1] + (point[1] - self.anchor[1]) * gain * self.mouse.height)

    def _scroll(self, y):
        if self.scroll_y is None:
            self.scroll_y = y
        elif abs(y - self.scroll_y) >= S.SCROLL_DEADZONE:
            self.mouse.scroll(round((self.scroll_y - y) * S.SCROLL_SPEED))
            self.scroll_y = y

    def _swipe(self, y, now):
        """Steady briefly to arm, then swipe. Up = FORWARD, down = BACK."""
        self.track = [(t, v) for t, v in self.track if now - t <= S.SWIPE_WINDOW]
        self.track.append((now, y))
        if not self.armed:
            recent = [v for t, v in self.track if now - t <= S.SWIPE_SETTLE]
            if (now - self.v_start >= S.SWIPE_SETTLE
                    and now - self.last_swipe >= S.SWIPE_COOLDOWN
                    and max(recent) - min(recent) < S.SWIPE_STILL):
                self.armed, self.track, self.note = True, [(now, y)], "- swipe now"
            return
        values = [v for _, v in self.track]
        up, down = max(values) - y, y - min(values)
        if max(up, down) >= S.SWIPE_DISTANCE:
            command = "FORWARD" if up > down else "BACK"
            sent = self.send(command) is not False
            self.note = f"- {command} sent" if sent else "- NOT SENT: connect side panel"
            print(command, "sent" if sent else "not sent: side panel not connected")
            self.last_swipe, self.armed, self.track = now, False, []