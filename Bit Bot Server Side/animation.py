import json

class Animation:
    def __init__(self,file_path=None,duration=None,animation_type=None,key_frames=None):
        self.duration = duration
        self.animation_type = animation_type
        self.key_frames = key_frames
        if file_path != None:
           self.load_from_file(file_path)
    
    def load_from_file(self,file_path):
        with open(file_path,'r') as file:
             data = json.load(file)
        self.duration = data['duration']
        self.animation_type = data['animation_type']
        self.key_frames = data['key_frames']