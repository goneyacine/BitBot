import os
from PyQt5 import QtWidgets,QtCore
from animation_player import AnimationPlayer
from animation import Animation
class AnimationsPanel(QtWidgets.QWidget):
    def __init__(self,animation_player:AnimationPlayer):
        super().__init__()
        self.animation_player = animation_player
        self.selected_animation_file = ''
        self.play_animation = False
        self.loop_animation = False
        self.main_layout = QtWidgets.QVBoxLayout()
        top_layout = QtWidgets.QHBoxLayout()
        animations_panel_title = QtWidgets.QLabel("Animations")
        animations_panel_title.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 10px;")
        top_layout.addWidget(animations_panel_title)
        refresh_button = QtWidgets.QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh)
        top_layout.addWidget(refresh_button)
        self.main_layout.addLayout(top_layout)
        self.animations_select_buttons = []
        self.center_layout = QtWidgets.QGridLayout()
        self.refresh()
        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setLayout(self.center_layout)
        scroll_area.setWidgetResizable(True)
        scroll_area.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.main_layout.addWidget(scroll_area)
        self.bottom_layout = QtWidgets.QHBoxLayout()
        self.selected_animation_label = QtWidgets.QLabel('')
        self.selected_animation_label.setStyleSheet("font-weight: bold; font-size: 16px;")
        self.bottom_layout.addWidget(self.selected_animation_label)
        self.play_pause_animation_button = QtWidgets.QPushButton('Play')
        self.play_pause_animation_button.clicked.connect(self.play_button_clicked)
        self.bottom_layout.addWidget(self.play_pause_animation_button)
        self.replay_animation_button = QtWidgets.QPushButton('Replay')
        self.replay_animation_button.clicked.connect(self.replay_button_clicked)
        self.bottom_layout.addWidget(self.replay_animation_button)
        self.loop_animation_checkbox = QtWidgets.QCheckBox('Loop')
        self.loop_animation_checkbox.stateChanged.connect(self.loop_animation_checkbox_toggled)
        self.bottom_layout.addWidget(self.loop_animation_checkbox)
        self.main_layout.addLayout(self.bottom_layout)
        self.setLayout(self.main_layout)
        
        
    def refresh(self):
        for animation_select_button in self.animations_select_buttons:
            animation_select_button.deleteLater()
        self.animations_select_buttons = []
        for file in os.listdir('animations'):
            if file.endswith('.json'):
                animation_select_button = QtWidgets.QPushButton(file.removesuffix('.json'))
                animation_select_button.clicked.connect(lambda checked=False, f=file:  self.select_animation(f))
                self.animations_select_buttons.append(animation_select_button)
                self.center_layout.addWidget(animation_select_button,int(len(self.animations_select_buttons)/3),len(self.animations_select_buttons) - int(len(self.animations_select_buttons)/3) * 3)
    def select_animation(self,animation_file):
        self.selected_animation_label.setText(animation_file.removesuffix('.json'))
        self.selected_animation_file = animation_file
        self.selected_animation = Animation('animations/'+ self.selected_animation_file)
        self.animation_player.animation_changed.emit(self.selected_animation)
    def play_button_clicked(self):
        self.play_animation = not self.play_animation
        self.play_pause_animation_button.setText('Play' if self.play_animation else 'Pause') 
        self.animation_player.is_playing_changed.emit(self.play_animation)
    def replay_button_clicked(self):
        self.animation_player.replay()
    def loop_animation_checkbox_toggled(self,state):
        self.loop_animation = (state == QtCore.Qt.Checked)
        self.animation_player.loop_changed.emit(self.loop_animation)
    