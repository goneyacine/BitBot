import time
from PyQt5 import QtCore
from animation import Animation

class AnimationPlayer(QtCore.QObject):
      
      delta_time_changed = QtCore.pyqtSignal(float)
      play_speed_changed = QtCore.pyqtSignal(float)
      animation_changed = QtCore.pyqtSignal(Animation)
      loop_changed = QtCore.pyqtSignal(bool)
      is_playing_changed = QtCore.pyqtSignal(bool)
      is_running_changed = QtCore.pyqtSignal(bool)
      pose_changed = QtCore.pyqtSignal(list, list, list, list)
      
      
      def __init__(self,delta_time=1/60,play_speed=1,animation=None,loop=False,is_playing=False):
          super().__init__()
          self.delta_time = delta_time
          self.play_speed = play_speed
          self.animation = animation
          self.loop = loop
          self.is_playing = is_playing
          self.is_running = True
          self.delta_time_changed.connect(self.set_delta_time)
          self.play_speed_changed.connect(self.set_play_speed)
          self.animation_changed.connect(self.set_animation)
          self.loop_changed.connect(self.set_loop)
          self.is_playing_changed.connect(self.set_is_playing)
          self.is_running_changed.connect(self.set_is_running)
      @QtCore.pyqtSlot(bool)
      def set_is_running(self,is_running):
          self.is_running = is_running
          
      @QtCore.pyqtSlot(float)
      def set_delta_time(self, dt):
          self.delta_time = dt

      @QtCore.pyqtSlot(float)
      def set_play_speed(self, speed):
          self.play_speed = speed
      
      @QtCore.pyqtSlot(object)
      def set_animation(self, animation):
          self.animation = animation
      
      @QtCore.pyqtSlot(bool)
      def set_loop(self, loop):
          self.loop = loop
      
      @QtCore.pyqtSlot(bool)
      def set_is_playing(self, playing):
          self.is_playing = playing

      def lerp(self,a, b, t):
          return a + (b - a) * t
      
      def lerp_list(self,a, b, t):
        """
        Linearly interpolate between two lists of numbers by t.
    
        a, b: lists or tuples of numbers, must be the same length
        t: float between 0 and 1
        """
        if not isinstance(a, (list, tuple)) or not isinstance(b, (list, tuple)):
            raise TypeError("Both a and b must be lists or tuples")
        if len(a) != len(b):
            raise ValueError("Lists must have the same length")
        
        return [round(ai + (bi - ai) * t,2) for ai, bi in zip(a, b)]
      def replay(self):
          self.animation_time = 0
          self.next_key_frame_index = 1
      
      @QtCore.pyqtSlot()
      def run(self):    
          self.animation_time = 0
          self.next_key_frame_index = 1
          last_time = time.monotonic()
          while self.is_running:
                if time.monotonic() - last_time >= self.delta_time and self.animation!= None and self.is_playing :
                    last_time = time.monotonic()
                    if self.animation_time < self.animation.duration and self.next_key_frame_index + 1 <= len(self.animation.key_frames):
                     t0 = self.animation.key_frames[self.next_key_frame_index - 1]['time']
                     t1 = self.animation.key_frames[self.next_key_frame_index]['time']

                     if t1 > t0:
                         interpolation_factor = (self.animation_time - t0) / (t1 - t0)
                     else:
                         interpolation_factor = 0.0
                     interpolation_factor = max(0.0, min(1.0, interpolation_factor))
                     l1_new_joint__angles = self.lerp_list(self.animation.key_frames[self.next_key_frame_index -1]['angles']['L1'],self.animation.key_frames[self.next_key_frame_index]['angles']['L1'],interpolation_factor)
                     l2_new_joint__angles = self.lerp_list(self.animation.key_frames[self.next_key_frame_index -1]['angles']['L2'],self.animation.key_frames[self.next_key_frame_index]['angles']['L2'],interpolation_factor)
                     l3_new_joint__angles = self.lerp_list(self.animation.key_frames[self.next_key_frame_index -1]['angles']['L3'],self.animation.key_frames[self.next_key_frame_index]['angles']['L3'],interpolation_factor)
                     l4_new_joint__angles = self.lerp_list(self.animation.key_frames[self.next_key_frame_index -1]['angles']['L4'],self.animation.key_frames[self.next_key_frame_index]['angles']['L4'],interpolation_factor)
                     self.pose_changed.emit(l1_new_joint__angles,l2_new_joint__angles,l3_new_joint__angles,l4_new_joint__angles)
                    if self.loop and self.animation_time > self.animation.duration:
                       self.animation_time = 0
                       self.next_key_frame_index = 1
                    self.animation_time += self.delta_time * self.play_speed
                    if self.next_key_frame_index < len(self.animation.key_frames) and self.animation_time >= self.animation.key_frames[self.next_key_frame_index]['time']:
                       self.next_key_frame_index += 1
                QtCore.QCoreApplication.processEvents()
                time.sleep(0.0001)
                    
                
        
       
          