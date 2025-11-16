import sys
from robot import Robot
import pyvista as pv
from pyvistaqt import QtInteractor
from PyQt5 import QtWidgets, QtCore
from widgets.joystick import Joystick
import numpy as np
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
        main_layout.addWidget(control_panel, stretch=1)
        # --- Left: 3D viewer (PyVista) ---
        self.plotter = QtInteractor(central_widget)
        main_layout.addWidget(self.plotter.interactor, stretch=3)
        # === Add everything to main layout ===
        main_layout.addWidget(self.plotter.interactor)
        main_layout.addWidget(control_panel)

        
        # --- leg rotations info ---
        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFixedHeight(300) 
        scroll_area.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOn)

        slider_container = QtWidgets.QWidget()
        slider_layout = QtWidgets.QVBoxLayout(slider_container)
        scroll_area.setWidget(slider_container)
        control_layout.addWidget(scroll_area)
        leg_info_title = QtWidgets.QLabel("Legs Data")
        leg_info_title.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 10px;")
        slider_layout.addWidget(leg_info_title)
        self.sliders = []
        for leg in range(4):
            leg_label = QtWidgets.QLabel(f"Leg {leg+1}")
            slider_layout.addWidget(leg_label)
            leg_sliders = []
            for j, joint_name in enumerate(['\u03B1', '\u03B2', '\u03B8']):
                label = QtWidgets.QLabel(joint_name)
                slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
                slider.setRange(0, 180)
                slider.setValue(90 - j *15)
                slider.valueChanged.connect(self.update_angles)
                slider_layout.addWidget(label)
                slider_layout.addWidget(slider)
                leg_sliders.append(slider)
            self.sliders.append(leg_sliders)

        control_layout.addStretch()
        # --- Add widgets to control panel ---
        title = QtWidgets.QLabel("Controls")
        title.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 10px;")
        control_layout.addWidget(title)

        #Add JoyStick
        self.joystick_1 = Joystick()
        self.joystick_2 = Joystick()
        control_layout.addWidget(self.joystick_1)
        control_layout.addWidget(self.joystick_2)

        # Color selection
        control_layout.addWidget(QtWidgets.QLabel("Body Color:"))
        self.body_color_input = QtWidgets.QLineEdit("red")
        control_layout.addWidget(self.body_color_input)
        control_layout.addWidget(QtWidgets.QLabel("Upper Leg Color:"))
        self.upper_leg_color_input = QtWidgets.QLineEdit("yellow")
        control_layout.addWidget(self.upper_leg_color_input)
        control_layout.addWidget(QtWidgets.QLabel("Lower Leg Color:"))
        self.lower_leg_color_input = QtWidgets.QLineEdit("blue")
        control_layout.addWidget(self.lower_leg_color_input)

        # Apply color button
        apply_color_btn = QtWidgets.QPushButton("Apply Color")
        apply_color_btn.clicked.connect(self.update_color)
        control_layout.addWidget(apply_color_btn)

        # Reset view button
        reset_btn = QtWidgets.QPushButton("Reset View")
        reset_btn.clicked.connect(self.plotter.reset_camera)
        control_layout.addWidget(reset_btn)

        # Spacer (pushes items up)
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
        self.plotter.camera.elevation =180
        self.plotter.add_axes()
        self.render()
        self.update_angles()

    def update_angles(self):
        """Update the numpy array from sliders and redraw robot"""
        for leg_index in range(4):
            for joint_index in range(3):
                self.robot.legs_rotations[leg_index, joint_index] = self.sliders[leg_index][joint_index].value()
        self.render()
    # --- Scene update functions ---
    def render(self):
        legs_joints_positions = self.robot.get_leg_joints_positions()
        for i in range(4):
            for j in range(3):
                self.robot.legs_joints_spheres[i][j].translate(legs_joints_positions[i,j] - self.robot.legs_joints_spheres[i][j].center,inplace=True)
            self.robot.legs_joints_connection_lines[i][0].points = np.array([np.ravel(legs_joints_positions[i,0]),np.ravel(legs_joints_positions[i,1])])
            self.robot.legs_joints_connection_lines[i][1].points = np.array([np.ravel(legs_joints_positions[i,1]),np.ravel(legs_joints_positions[i,2])])
            
        self.plotter.update()

    def update_color(self):
        body_color_text = self.body_color_input.text().strip()
        upper_leg_color_text = self.upper_leg_color_input.text().strip()
        lower_leg_color_text = self.lower_leg_color_input.text().strip()
        self.body_color = body_color_text if body_color_text else "red"
        self.upper_leg_color = upper_leg_color_text if upper_leg_color_text else "yellow"
        self.lower_leg_color = lower_leg_color_text if lower_leg_color_text else "blue"
        self.render()


if __name__ == "__main__":
    robot = Robot(length=215,width=179,height=30,upper_leg_len=120,lower_leg_len=120)
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow(robot=robot)
    window.show()
    sys.exit(app.exec_())
