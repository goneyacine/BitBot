"""
gait_controller.py

Runs GaitEngine on a QTimer in the SAME thread as the rest of the GUI --
not a separate QThread with a hand-rolled busy-loop.

Why not a worker thread: the per-tick cost here is cheap (four small
numerical IK solves, sub-millisecond total each) -- there's nothing
expensive to move off the main thread. PyVista/VTK rendering has to
happen on the main thread regardless, so a worker thread only ever
produces the *command* to render; the render itself still gets
marshalled back to the main thread via a queued cross-thread signal.

The previous QThread version drove its loop with
`while: processEvents(); sleep(0.0001)` -- a tight busy-loop like that
can spin thousands of times a second and starve the main thread's own
event processing. That's what caused "robot doesn't visibly move until
you touch the viewport": pose updates were arriving and being applied,
but the queued render calls were sitting behind a CPU-starved backlog
that only got flushed when a high-priority native input event (dragging
the 3D view) forced Qt to catch up. It's also what "blocks everything"
was -- a full CPU core permanently pegged by a loop that wasn't doing
anything useful with it.

A QTimer on the main thread is a normal scheduled callback inside Qt's
own event loop -- it can't starve itself, and pose_changed ->
on_pose_changed -> render() happens synchronously every tick with no
backlog possible.
"""

from PyQt5 import QtCore
from gait_engine import GaitEngine


class GaitController(QtCore.QObject):
    pose_changed = QtCore.pyqtSignal(list, list, list, list)

    def __init__(self, robot_length, robot_width, upper_leg_len, lower_leg_len, tick_hz=30, parent=None):
        super().__init__(parent)
        self.engine = GaitEngine(robot_length, robot_width, upper_leg_len, lower_leg_len)
        self._elapsed = QtCore.QElapsedTimer()

        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(int(1000 / tick_hz))
        self._timer.timeout.connect(self._tick)

    def set_command(self, vx: float, vy: float, omega: float):
        self.engine.set_command(vx, vy, omega)

    def set_height(self, height: float):
        self.engine.set_height(height)

    def set_leg_trim(self, leg_index: int, trim_mm: float):
        self.engine.set_leg_trim(leg_index, trim_mm)

    def set_active(self, active: bool):
        if active:
            self._elapsed.start()
            self._timer.start()
        else:
            self._timer.stop()
            self.engine.set_command(0.0, 0.0, 0.0)

    def _tick(self):
        dt = max(self._elapsed.restart(), 1) / 1000.0
        self.engine.update(dt)
        a = self.engine.leg_angles
        self.pose_changed.emit(list(a[0]), list(a[1]), list(a[2]), list(a[3]))