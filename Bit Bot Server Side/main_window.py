from robot import Robot
import pyvista as pv
from pyvistaqt import QtInteractor
from PyQt5 import QtWidgets, QtCore
from widgets.joystick import Joystick
import numpy as np
from inverse_kinematics import inverse_kinematics
from animations_panel import AnimationsPanel
class MainWindow(QtWidgets.QMainWindow):
    def __init__(self,robot:Robot):
        super().__init__()
        self.robot = robot
        self.setWindowTitle("BitBot")
        self.setGeometry(100, 100, 1000, 700)

        # --- Central widget and main layout ---
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QtWidgets.QHBoxLayout(central_widget)    

        # --- Right: Control panel ---
        control_panel = QtWidgets.QFrame()
        control_panel.setFrameShape(QtWidgets.QFrame.StyledPanel)
        control_layout = QtWidgets.QVBoxLayout(control_panel)
        # --- Left: 3D viewer (PyVista) ---
        self.plotter = QtInteractor(central_widget)
        main_layout.addWidget(self.plotter.interactor, stretch=3)
        # === Add everything to main layout ===
        main_layout.addWidget(self.plotter.interactor)
        main_layout.addWidget(control_panel)

        # --- Add widgets to control panel ---
        title = QtWidgets.QLabel("Control Panel")
        title.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 10px;")
        control_layout.addWidget(title)
        
        # --- leg rotations info ---
        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFixedHeight(500) 
        scroll_area.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOn)

        slider_container = QtWidgets.QWidget()
        leg_data_layout = QtWidgets.QVBoxLayout(slider_container)
        scroll_area.setWidget(slider_container)
        control_layout.addWidget(scroll_area)
        leg_info_title = QtWidgets.QLabel("Legs Data")
        leg_info_title.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 10px;")
        leg_data_layout.addWidget(leg_info_title)
        self.legs_joints_angles_spin_boxes = []
        self.foot_positions_spin_boxes = []
        for leg in range(4):
            leg_label = QtWidgets.QLabel(f"Leg {leg+1}")
            leg_label.setStyleSheet("font-weight: bold; font-size: 12px; margin-bottom: 10px;")
            leg_data_layout.addWidget(leg_label)
            joints_angles_spin_boxes = []
            feet_positions_spin_boxes = []
            leg_joints_angles_spin_boxes_layout = QtWidgets.QHBoxLayout()
            feet_position_spin_boxes_layout = QtWidgets.QHBoxLayout()
            for j, axis in enumerate(['x', 'y', 'z']):
                label = QtWidgets.QLabel(axis)
                spin_box = QtWidgets.QDoubleSpinBox()
                spin_box.setRange(-240, 240)
                spin_box.setValue(1)
                spin_box.valueChanged.connect(self.update_feet_positions)
                spin_box_layout = QtWidgets.QVBoxLayout()
                spin_box_layout.addWidget(label)
                spin_box_layout.addWidget(spin_box)
                feet_position_spin_boxes_layout.addLayout(spin_box_layout)
                feet_positions_spin_boxes.append(spin_box)
            feet_position_label = QtWidgets.QLabel('Feet Position :')
            leg_data_layout.addWidget(feet_position_label)
            leg_data_layout.addLayout(feet_position_spin_boxes_layout)
            self.foot_positions_spin_boxes.append(feet_positions_spin_boxes)
            for j, joint_name in enumerate(['\u03B1', '\u03B2', '\u03B8']):
                label = QtWidgets.QLabel(joint_name)
                spin_box = QtWidgets.QDoubleSpinBox()
                spin_box.setRange(0, 180)
                spin_box.setValue(90 - j *15)
                spin_box.valueChanged.connect(self.update_angles)
                spin_box_layout = QtWidgets.QVBoxLayout()
                spin_box_layout.addWidget(label)
                spin_box_layout.addWidget(spin_box)
                leg_joints_angles_spin_boxes_layout.addLayout(spin_box_layout)
                joints_angles_spin_boxes.append(spin_box)
            joints_angles_label = QtWidgets.QLabel('Joints Angels :')
            leg_data_layout.addWidget(joints_angles_label)
            leg_data_layout.addLayout(leg_joints_angles_spin_boxes_layout)
            self.legs_joints_angles_spin_boxes.append(joints_angles_spin_boxes)

        control_layout.addStretch()
        
        
        # --- Setup The Animations Panel ---
        
        self.animations_panel = AnimationsPanel()
        control_layout.addWidget(self.animations_panel)
        
        control_layout.addStretch()
        

        # --- Initialize PyVista scene ---
        self.radius = 1.0
        self.body_color = "red"
        self.upper_leg_color = "yellow"
        self.lower_leg_color = "blue"
        self.plotter.add_mesh(self.robot.body_box, color=self.body_color,show_edges=True)
        for i in range(4):
            for j in range(3):
                self.plotter.add_mesh(self.robot.legs_joints_spheres[i][j],color='black',show_edges=False)
            self.plotter.add_mesh(self.robot.legs_joints_connection_lines[i][0],line_width=20,color=self.upper_leg_color)
            self.plotter.add_mesh(self.robot.legs_joints_connection_lines[i][1],line_width=20,color=self.lower_leg_color)
        self.plotter.add_mesh(pv.Plane(j_size=1000,i_size=1000,center=(0,0,250)),show_edges=True,color='purple')
        self.plotter.add_mesh(pv.Text3D('L1',center=(107.5,-89.5,-50),normal=(-1,0,0),depth=5,height=20,width=30))
        self.plotter.add_mesh(pv.Text3D('L2',center=(107.5,89.5,-50),normal=(-1,0,0),depth=5,height=20,width=30))
        self.plotter.add_mesh(pv.Text3D('L3',center=(-107.5,-89.5,-50),normal=(-1,0,0),depth=5,height=20,width=30))
        self.plotter.add_mesh(pv.Text3D('L4',center=(-107.5,89.5,-50),normal=(-1,0,0),depth=5,height=20,width=30))
        self.plotter.camera.elevation =180
        self.plotter.add_axes()
        self.render()
        self.update_angles()
        self.update_feet_positions()

    def update_angles(self):
        for leg_index in range(4):
            for i in range(3):
                self.robot.legs_rotations[leg_index, i] = self.legs_joints_angles_spin_boxes[leg_index][i].value()
                self.foot_positions_spin_boxes[leg_index][i].blockSignals(True)
                self.foot_positions_spin_boxes[leg_index][i].setValue(float(self.robot.get_leg_joints_positions()[leg_index,2,0,i]))
                self.foot_positions_spin_boxes[leg_index][i].blockSignals(False)

        self.render()
    
    def update_feet_positions(self):
        for leg_index in range(4):
            feet_positions = [self.foot_positions_spin_boxes[leg_index][i].value() for i in range(3)]
            self.robot.legs_rotations[leg_index] = list(inverse_kinematics(feet_positions[0],feet_positions[1],feet_positions[2],self.robot.upper_leg_len,self.robot.lower_leg_len))
        
            for joint_index in range(3):
                self.legs_joints_angles_spin_boxes[leg_index][joint_index].blockSignals(True)
                self.legs_joints_angles_spin_boxes[leg_index][joint_index].setValue(self.robot.legs_rotations[leg_index][joint_index])
                self.legs_joints_angles_spin_boxes[leg_index][joint_index].blockSignals(False)
        self.render()
        
    def render(self):
        foot_positions = self.robot.get_leg_joints_positions()
        for i in range(4):
            for j in range(3):
                self.robot.legs_joints_spheres[i][j].translate(foot_positions[i,j] - self.robot.legs_joints_spheres[i][j].center,inplace=True)
            self.robot.legs_joints_connection_lines[i][0].points = np.array([np.ravel(foot_positions[i,0]),np.ravel(foot_positions[i,1])])
            self.robot.legs_joints_connection_lines[i][1].points = np.array([np.ravel(foot_positions[i,1]),np.ravel(foot_positions[i,2])])
            
            
        self.plotter.update()

    def update_color(self):
        body_color_text = self.body_color_input.text().strip()
        upper_leg_color_text = self.upper_leg_color_input.text().strip()
        lower_leg_color_text = self.lower_leg_color_input.text().strip()
        self.body_color = body_color_text if body_color_text else "red"
        self.upper_leg_color = upper_leg_color_text if upper_leg_color_text else "yellow"
        self.lower_leg_color = lower_leg_color_text if lower_leg_color_text else "blue"
        self.render()
    def refresh_animation_panel():
        pass
