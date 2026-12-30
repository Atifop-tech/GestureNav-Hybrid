"""Screen mapping and safe access to the real Windows pointer."""
from config import settings as S


def map_to_screen(x, y, width, height):
    """Camera coordinates (0..1, already mirrored) to pixels, clear of fail-safe corners."""
    def scale(value, size):
        unit = (value - S.MARGIN) / (1 - 2 * S.MARGIN)
        return 2 + min(max(unit, 0.0), 1.0) * (size - 5)
    return scale(x, width), scale(y, height)


class Mouse:
    def __init__(self, backend=None):
        if backend is None:
            import pyautogui as backend
        self.api = backend
        self.api.PAUSE = 0
        self.api.FAILSAFE = True
        self.width, self.height = backend.size()
        self.held = False

    def position(self):
        return tuple(self.api.position())

    def move(self, x, y):
        """Move with adaptive smoothing: steady when slow, quick when fast."""
        cx, cy = self.position()
        dx = min(max(x, 2), self.width - 3) - cx
        dy = min(max(y, 2), self.height - 3) - cy
        distance = (dx * dx + dy * dy) ** 0.5
        if distance < 3:
            return
        alpha = min(0.85, 0.2 + distance / 250)
        self.api.moveTo(round(cx + dx * alpha), round(cy + dy * alpha))

    def press(self):
        if not self.held:
            self.held = True
            self.api.mouseDown()

    def release(self):
        if not self.held:
            return
        failsafe, self.api.FAILSAFE = self.api.FAILSAFE, False
        try:
            self.api.mouseUp()
            self.held = False
        finally:
            self.api.FAILSAFE = failsafe

    def scroll(self, amount):
        self.api.scroll(amount)