"""
animation_player.py

Same public API as before (all the *_changed signals, replay(), pose_changed),
so animations_panel.py and main_window.py need no changes beyond how this
object is constructed -- no more QThread/moveToThread.

Previously this ran on its own QThread via a hand-rolled
`while: processEvents(); sleep(0.0001)` loop -- the same pattern (and the
same bug) as the original gait_controller.py: sleeping 0.1ms regardless of
the actual delta_time meant spinning up to ~10,000 times a second, pegging
a full CPU core for no benefit, since interpolating between two keyframes
is cheap and the resulting pose still has to cross back onto the main
thread to be rendered by PyVista/VTK either way.

A QTimer running at the animation's own delta_time is simpler, doesn't
busy-wait, and can't starve the main thread's event processing.
"""

from PyQt5 import QtCore
from animation import Animation


class AnimationPlayer(QtCore.QObject):

    delta_time_changed = QtCore.pyqtSignal(float)
    play_speed_changed = QtCore.pyqtSignal(float)
    animation_changed = QtCore.pyqtSignal(Animation)
    loop_changed = QtCore.pyqtSignal(bool)
    is_playing_changed = QtCore.pyqtSignal(bool)
    is_running_changed = QtCore.pyqtSignal(bool)  # kept for API compatibility -- now just pauses/resumes the QTimer
    pose_changed = QtCore.pyqtSignal(list, list, list, list)

    def __init__(self, delta_time=1 / 60, play_speed=1, animation=None, loop=False, is_playing=False, parent=None):
        super().__init__(parent)
        self.delta_time = delta_time
        self.play_speed = play_speed
        self.animation = animation
        self.loop = loop
        self.is_playing = is_playing
        self.is_running = True

        self.animation_time = 0
        self.next_key_frame_index = 1

        self.delta_time_changed.connect(self.set_delta_time)
        self.play_speed_changed.connect(self.set_play_speed)
        self.animation_changed.connect(self.set_animation)
        self.loop_changed.connect(self.set_loop)
        self.is_playing_changed.connect(self.set_is_playing)
        self.is_running_changed.connect(self.set_is_running)

        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(max(1, int(self.delta_time * 1000)))
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    @QtCore.pyqtSlot(bool)
    def set_is_running(self, is_running):
        self.is_running = is_running
        if not is_running:
            self._timer.stop()
        elif not self._timer.isActive():
            self._timer.start()

    @QtCore.pyqtSlot(float)
    def set_delta_time(self, dt):
        self.delta_time = dt
        self._timer.setInterval(max(1, int(dt * 1000)))

    @QtCore.pyqtSlot(float)
    def set_play_speed(self, speed):
        self.play_speed = speed

    @QtCore.pyqtSlot(object)
    def set_animation(self, animation):
        self.animation = animation
        self.replay()

    @QtCore.pyqtSlot(bool)
    def set_loop(self, loop):
        self.loop = loop

    @QtCore.pyqtSlot(bool)
    def set_is_playing(self, playing):
        self.is_playing = playing

    def lerp(self, a, b, t):
        return a + (b - a) * t

    def lerp_list(self, a, b, t):
        """
        Linearly interpolate between two lists of numbers by t.

        a, b: lists or tuples of numbers, must be the same length
        t: float between 0 and 1
        """
        if not isinstance(a, (list, tuple)) or not isinstance(b, (list, tuple)):
            raise TypeError("Both a and b must be lists or tuples")
        if len(a) != len(b):
            raise ValueError("Lists must have the same length")

        return [round(ai + (bi - ai) * t, 2) for ai, bi in zip(a, b)]

    def replay(self):
        self.animation_time = 0
        self.next_key_frame_index = 1

    @QtCore.pyqtSlot()
    def _tick(self):
        if self.animation is None or not self.is_playing:
            return

        if self.animation_time < self.animation.duration and self.next_key_frame_index + 1 <= len(self.animation.key_frames):
            t0 = self.animation.key_frames[self.next_key_frame_index - 1]['time']
            t1 = self.animation.key_frames[self.next_key_frame_index]['time']

            if t1 > t0:
                interpolation_factor = (self.animation_time - t0) / (t1 - t0)
            else:
                interpolation_factor = 0.0
            interpolation_factor = max(0.0, min(1.0, interpolation_factor))

            l1_new_joint_angles = self.lerp_list(self.animation.key_frames[self.next_key_frame_index - 1]['angles']['L1'], self.animation.key_frames[self.next_key_frame_index]['angles']['L1'], interpolation_factor)
            l2_new_joint_angles = self.lerp_list(self.animation.key_frames[self.next_key_frame_index - 1]['angles']['L2'], self.animation.key_frames[self.next_key_frame_index]['angles']['L2'], interpolation_factor)
            l3_new_joint_angles = self.lerp_list(self.animation.key_frames[self.next_key_frame_index - 1]['angles']['L3'], self.animation.key_frames[self.next_key_frame_index]['angles']['L3'], interpolation_factor)
            l4_new_joint_angles = self.lerp_list(self.animation.key_frames[self.next_key_frame_index - 1]['angles']['L4'], self.animation.key_frames[self.next_key_frame_index]['angles']['L4'], interpolation_factor)
            self.pose_changed.emit(l1_new_joint_angles, l2_new_joint_angles, l3_new_joint_angles, l4_new_joint_angles)

        if self.loop and self.animation_time > self.animation.duration:
            self.animation_time = 0
            self.next_key_frame_index = 1

        self.animation_time += self.delta_time * self.play_speed
        if self.next_key_frame_index < len(self.animation.key_frames) and self.animation_time >= self.animation.key_frames[self.next_key_frame_index]['time']:
            self.next_key_frame_index += 1