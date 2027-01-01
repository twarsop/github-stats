import shutil
import sys

BAR_WIDTH = 30
CLEAR_LINE = "\r\033[K"

class Progress:
    """A status bar on the last line of the terminal. Nothing is drawn when stderr isn't a terminal, e.g. in CI or when redirected to a file"""

    def __init__(self, stream=None):
        self.stream = stream or sys.stderr
        self.enabled = self.stream.isatty()
        self.line = ""

    def update(self, completed, total, status):
        fraction = completed / total if total else 1
        filled = int(BAR_WIDTH * fraction)
        self.line = f"[{'#' * filled}{'-' * (BAR_WIDTH - filled)}] {int(fraction * 100):3d}% {status}"
        self._draw()

    def log(self, message):
        """Prints a message above the status bar"""
        if self.enabled:
            self.stream.write(CLEAR_LINE)
        self.stream.write(f"{message}\n")
        self._draw()

    def clear(self):
        self.line = ""
        self._draw()

    def _draw(self):
        if self.enabled:
            # A line which wraps can't be cleared, so cut it to fit
            width = shutil.get_terminal_size().columns - 1
            self.stream.write(CLEAR_LINE + self.line[:width])
        self.stream.flush()
