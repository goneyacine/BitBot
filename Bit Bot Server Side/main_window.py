from robot import Robot
import pyvista as pv
from pyvistaqt import QtInteractor
from PyQt5 import QtWidgets, QtCore
from widgets.joystick import Joystick
import numpy as np
import time
from animations_panel import AnimationsPanel
from animation_player import AnimationPlayer
from gait_controller import GaitController
from udp_socket_server import UDPSocketServer


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, robot: Robot):
        super().__init__()
        self.robot = robot
        self.setWindowTitle("BitBot")
        self.setGeometry(100, 100, 1000, 700)

        # --- Central widget and main layout ---
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QtWidgets.QHBoxLayout(central_widget)

        self.socket_thread = UDPSocketServer()
        self.socket_thread.start()
        # --- Right: Control panel (whole panel scrolls as one unit -- no nested scroll areas) ---
        control_scroll = QtWidgets.QScrollArea()
        control_scroll.setWidgetResizable(True)
        control_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        control_scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        control_panel = QtWidgets.QWidget()
        control_panel.setMinimumWidth(280)
        control_layout = QtWidgets.QVBoxLayout(control_panel)
        control_scroll.setWidget(control_panel)
        # --- Left: 3D viewer (PyVista) ---
        self.plotter = QtInteractor(central_widget)
        main_layout.addWidget(self.plotter.interactor, stretch=3)
        main_layout.addWidget(control_scroll, stretch=1)

        # --- Add widgets to control panel ---
        title = QtWidgets.QLabel("Control Panel")
        title.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 10px;")
        control_layout.addWidget(title)

        # --- leg rotations info ---
        leg_data_container = QtWidgets.QWidget()
        leg_data_layout = QtWidgets.QVBoxLayout(leg_data_container)
        control_layout.addWidget(leg_data_container)
        leg_info_title = QtWidgets.QLabel("Legs Data")
        leg_info_title.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 10px;")
        leg_data_layout.addWidget(leg_info_title)
        self.legs_joints_angles_spin_boxes = []
        self.legs_joints_angles_stacks = []
        self.legs_joints_angles_labels = []
        for leg in range(4):
            leg_label = QtWidgets.QLabel(f"Leg {leg+1}")
            leg_label.setStyleSheet("font-weight: bold; font-size: 12px; margin-bottom: 10px;")
            leg_data_layout.addWidget(leg_label)
            joints_angles_spin_boxes = []
            joints_angles_stacks = []
            joints_angles_labels = []
            leg_joints_angles_spin_boxes_layout = QtWidgets.QHBoxLayout()
            for j, joint_name in enumerate(['\u03B1', '\u03B2', '\u03B8']):
                stack = QtWidgets.QStackedWidget()
                label = QtWidgets.QLabel(joint_name)
                spin_box = QtWidgets.QDoubleSpinBox()
                if joint_name == '\u03B1':
                    spin_box.setRange(0, 100)
                elif joint_name == '\u03B2':
                    spin_box.setRange(10, 170)
                else:
                    spin_box.setRange(70, 150)
                angle_label = QtWidgets.QLabel('1')
                if j == 0:
                    spin_box.setValue(0)
                elif j == 1:
                    spin_box.setValue(90)
                else:
                    spin_box.setValue(70)
                stack.addWidget(angle_label)
                stack.addWidget(spin_box)
                spin_box.valueChanged.connect(self.update_angles)
                spin_box_layout = QtWidgets.QVBoxLayout()
                spin_box_layout.addWidget(label)
                spin_box_layout.addWidget(stack)
                leg_joints_angles_spin_boxes_layout.addLayout(spin_box_layout)
                joints_angles_spin_boxes.append(spin_box)
                joints_angles_stacks.append(stack)
                joints_angles_labels.append(angle_label)
            joints_angles_label = QtWidgets.QLabel('Joints Angels :')
            leg_data_layout.addWidget(joints_angles_label)
            leg_data_layout.addLayout(leg_joints_angles_spin_boxes_layout)
            self.legs_joints_angles_spin_boxes.append(joints_angles_spin_boxes)
            self.legs_joints_angles_labels.append(joints_angles_labels)
            self.legs_joints_angles_stacks.append(joints_angles_stacks)

        control_layout.addStretch()

        # Create the worker
        self.animation_player = AnimationPlayer(
            delta_time=1 / 60,
            play_speed=3,
            animation=None,
            loop=False,
            is_playing=False,
        )

        self.animation_player.pose_changed.connect(self.on_pose_changed)
        # --- Setup The Animations Panel ---

        self.animations_panel = AnimationsPanel(self.animation_player)
        control_layout.addWidget(self.animations_panel)

        control_layout.addStretch()

        # --- Gait engine (walk mode) ---
        self.gait_controller = GaitController(
            self.robot.length, self.robot.width,
            self.robot.upper_leg_len, self.robot.lower_leg_len,
        )
        # Same pose_changed signature as AnimationPlayer -- reuses on_pose_changed,
        # no duplicate "push a new pose to the view + socket" logic needed.
        self.gait_controller.pose_changed.connect(self.on_pose_changed)

        gait_group = QtWidgets.QGroupBox("Walk mode")
        gait_layout = QtWidgets.QVBoxLayout(gait_group)

        self.walk_mode_checkbox = QtWidgets.QCheckBox("Enable gait engine")
        self.walk_mode_checkbox.toggled.connect(self.on_walk_mode_toggled)
        gait_layout.addWidget(self.walk_mode_checkbox)

        joystick_row = QtWidgets.QHBoxLayout()
        self.joystick = Joystick()
        self.joystick.setFixedSize(140, 140)
        self.joystick.moved.connect(self.on_joystick_moved)
        self.joystick.released.connect(self.on_joystick_released)
        joystick_row.addWidget(self.joystick)
        gait_layout.addLayout(joystick_row)

        turn_label = QtWidgets.QLabel("Turn")
        gait_layout.addWidget(turn_label)
        self.turn_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.turn_slider.setRange(-100, 100)
        self.turn_slider.setValue(0)
        self.turn_slider.valueChanged.connect(self.on_turn_changed)
        gait_layout.addWidget(self.turn_slider)

        height_label = QtWidgets.QLabel("Body height (mm)")
        gait_layout.addWidget(height_label)
        self.height_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.height_slider.setRange(70, 180)
        self.height_slider.setValue(120)
        self.height_slider.valueChanged.connect(self.on_height_changed)
        gait_layout.addWidget(self.height_slider)

        trim_title = QtWidgets.QLabel("Leg height trim (mm)")
        trim_title.setStyleSheet("margin-top: 8px;")
        gait_layout.addWidget(trim_title)
        trim_hint = QtWidgets.QLabel("+ raises that corner, - lowers it")
        trim_hint.setStyleSheet("color: gray; font-size: 10px;")
        gait_layout.addWidget(trim_hint)
        self.leg_trim_sliders = []
        leg_trim_names = ["L1 (front-right)", "L2 (front-left)", "L3 (back-left)", "L4 (back-right)"]
        for leg_index, name in enumerate(leg_trim_names):
            row = QtWidgets.QHBoxLayout()
            label = QtWidgets.QLabel(name)
            label.setFixedWidth(90)
            slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
            slider.setRange(-60, 60)
            slider.setValue(0)
            slider.valueChanged.connect(lambda value, i=leg_index: self.on_leg_trim_changed(i, value))
            row.addWidget(label)
            row.addWidget(slider)
            gait_layout.addLayout(row)
            self.leg_trim_sliders.append(slider)

        control_layout.addWidget(gait_group)
        control_layout.addStretch()

        self._cmd_vx = 0.0
        self._cmd_vy = 0.0

        # --- Initialize PyVista scene ---
        self.radius = 1.0
        self.body_color = "red"
        self.upper_leg_color = "yellow"
        self.lower_leg_color = "blue"
        self.plotter.add_mesh(self.robot.body_box, color=self.body_color, show_edges=True)
        for i in range(4):
            for j in range(3):
                self.plotter.add_mesh(self.robot.legs_joints_spheres[i][j], color='black', show_edges=False)
            self.plotter.add_mesh(self.robot.legs_joints_connection_lines[i][0], line_width=20, color=self.upper_leg_color)
            self.plotter.add_mesh(self.robot.legs_joints_connection_lines[i][1], line_width=20, color=self.lower_leg_color)
        self.ground_grid_base_points, ground_grid_lines = self._build_ground_grid()
        self.ground_grid_mesh = pv.PolyData(self.ground_grid_base_points.copy(), lines=ground_grid_lines)
        self.ground_actor = self.plotter.add_mesh(self.ground_grid_mesh, color='purple', line_width=1.5, opacity=0.6)
        self._ground_offset_x = 0.0
        self._ground_offset_y = 0.0
        self._ground_yaw = 0.0
        self._last_ground_update_time = time.monotonic()
        self.plotter.add_mesh(pv.Text3D('L1', center=(107.5, -89.5, -50), normal=(-1, 0, 0), depth=5, height=20, width=30))
        self.plotter.add_mesh(pv.Text3D('L2', center=(107.5, 89.5, -50), normal=(-1, 0, 0), depth=5, height=20, width=30))
        self.plotter.add_mesh(pv.Text3D('L3', center=(-107.5, -89.5, -50), normal=(-1, 0, 0), depth=5, height=20, width=30))
        self.plotter.add_mesh(pv.Text3D('L4', center=(-107.5, 89.5, -50), normal=(-1, 0, 0), depth=5, height=20, width=30))
        self.plotter.camera.elevation = 180
        self.plotter.add_axes()
        self.render()
        self.update_angles()
        self.animation_player.is_playing_changed.connect(self.animation_is_playing_changed)
        self.set_manual_mode()

    @QtCore.pyqtSlot(list, list, list, list)
    def on_pose_changed(self, l1, l2, l3, l4):
        self.robot.legs_rotations[0] = l1
        self.robot.legs_rotations[1] = l2
        self.robot.legs_rotations[2] = l3
        self.robot.legs_rotations[3] = l4
        for i in range(3):
            self.legs_joints_angles_labels[0][i].setText(str(l1[i]))
            self.legs_joints_angles_labels[1][i].setText(str(l2[i]))
            self.legs_joints_angles_labels[2][i].setText(str(l3[i]))
            self.legs_joints_angles_labels[3][i].setText(str(l4[i]))
        self.socket_thread.send_data_signal.emit([x for row in self.robot.legs_rotations for x in row])
        self.render()

    def update_angles(self):
        for leg_index in range(4):
            for i in range(3):
                self.robot.legs_rotations[leg_index, i] = self.legs_joints_angles_spin_boxes[leg_index][i].value()
        self.socket_thread.send_data_signal.emit([x for row in self.robot.legs_rotations for x in row])
        self.render()

    def render(self):
        foot_positions = self.robot.get_leg_joints_positions()
        camera_dz = -self.ground_actor.GetPosition()[2]
        self.ground_actor.SetPosition(0, 0, 0)
        for i in range(4):
            for j in range(3):
                self.robot.legs_joints_spheres[i][j].translate(foot_positions[i, j] - self.robot.legs_joints_spheres[i][j].center, inplace=True)
                if foot_positions[i, j][0][2] > self.ground_actor.GetPosition()[2]:
                    self.ground_actor.SetPosition(0, 0, foot_positions[i, j][0][2] + 10)
            self.robot.legs_joints_connection_lines[i][0].points = np.array([np.ravel(foot_positions[i, 0]), np.ravel(foot_positions[i, 1])])
            self.robot.legs_joints_connection_lines[i][1].points = np.array([np.ravel(foot_positions[i, 1]), np.ravel(foot_positions[i, 2])])
        camera_dz += self.ground_actor.GetPosition()[2]
        self.plotter.camera.position = (self.plotter.camera.position[0], self.plotter.camera.position[1], self.plotter.camera.position[2] + camera_dz)
        self.plotter.camera.focal_point = (self.plotter.camera.focal_point[0], self.plotter.camera.focal_point[1], self.plotter.camera.focal_point[2] + camera_dz)

        self._update_ground_motion_effect()
        self.plotter.render()

    # Grid spacing/extent for the ground motion effect (mm) -- purely visual, not physical.
    GROUND_GRID_SPACING = 60.0
    GROUND_GRID_EXTENT = 600.0
    # How fast the grid scrolls/spins per unit of commanded vx/vy/omega (mm/s and rad/s
    # at a command magnitude of 1.0) -- tuned to roughly match how far the gait engine's
    # own stride actually moves the feet, so the ground doesn't look faster or slower
    # than the legs walking over it. Adjust if it looks off once you see it on real hardware.
    GROUND_SCROLL_SPEED = 90.0
    GROUND_YAW_SPEED = 1.4

    @staticmethod
    def _build_ground_grid(extent=None, spacing=None):
        """
        Builds one flat grid of line segments (a checkerboard-style floor
        pattern without needing a texture image) centered at the origin.
        Returns (points, lines) in the format pv.PolyData(points, lines=lines)
        expects.
        """
        extent = MainWindow.GROUND_GRID_EXTENT if extent is None else extent
        spacing = MainWindow.GROUND_GRID_SPACING if spacing is None else spacing
        coords = np.arange(-extent, extent + spacing, spacing)
        points = []
        lines = []
        idx = 0
        for c in coords:
            points.append([c, -extent, 0.0])
            points.append([c, extent, 0.0])
            lines += [2, idx, idx + 1]
            idx += 2
        for c in coords:
            points.append([-extent, c, 0.0])
            points.append([extent, c, 0.0])
            lines += [2, idx, idx + 1]
            idx += 2
        return np.array(points, dtype=float), np.array(lines, dtype=np.int64)

    def _update_ground_motion_effect(self):
        """
        Scrolls and spins the ground grid opposite to the robot's current
        commanded velocity, so a stationary robot appears to walk/turn over
        a moving floor -- the same "treadmill" illusion used in the gait
        engine's own interactive preview, just applied to the real 3D view.

        The grid is periodic (see _build_ground_grid), so the scroll offset
        is wrapped modulo the grid spacing -- the actor never has to travel
        an unbounded distance, it just resets seamlessly every tile.

        This is a visual cue, not real odometry: offset is accumulated in
        the grid's own unrotated frame and rotation is applied on top, which
        is exactly correct for walking straight or turning in place (the two
        common cases), and only an approximation during a simultaneous arc
        (walking while turning) -- acceptable for a "sense of motion" effect.
        """
        now = time.monotonic()
        dt = min(now - self._last_ground_update_time, 0.1)  # clamp in case of a long gap (e.g. startup)
        self._last_ground_update_time = now

        engine = self.gait_controller.engine
        vx, vy, omega = engine.vx, engine.vy, engine.omega

        spacing = self.GROUND_GRID_SPACING
        self._ground_offset_x = (self._ground_offset_x - vx * self.GROUND_SCROLL_SPEED * dt) % spacing
        self._ground_offset_y = (self._ground_offset_y - vy * self.GROUND_SCROLL_SPEED * dt) % spacing
        self._ground_yaw = (self._ground_yaw - omega * self.GROUND_YAW_SPEED * dt) % (2 * np.pi)

        xy = self.ground_grid_base_points[:, :2].copy()
        xy[:, 0] += self._ground_offset_x
        xy[:, 1] += self._ground_offset_y
        cos_yaw, sin_yaw = np.cos(self._ground_yaw), np.sin(self._ground_yaw)
        rotation = np.array([[cos_yaw, -sin_yaw], [sin_yaw, cos_yaw]])
        xy = xy @ rotation.T

        self.ground_grid_mesh.points = np.column_stack([xy, self.ground_grid_base_points[:, 2]])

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

    def set_animation_mode(self):
        for stacks in self.legs_joints_angles_stacks:
            for stack in stacks:
                stack.setCurrentIndex(0)

    def set_manual_mode(self):
        for stacks in self.legs_joints_angles_stacks:
            for stack in stacks:
                stack.setCurrentIndex(1)

    def set_gait_mode(self):
        # Same read-only label display as animation mode -- the gait engine
        # is driving the pose, not the spin boxes.
        for stacks in self.legs_joints_angles_stacks:
            for stack in stacks:
                stack.setCurrentIndex(0)

    @QtCore.pyqtSlot(bool)
    def animation_is_playing_changed(self, is_playing):
        if is_playing:
            # Don't let animation and gait engine fight over the socket.
            if self.walk_mode_checkbox.isChecked():
                self.walk_mode_checkbox.setChecked(False)
            self.set_animation_mode()
        else:
            if not self.walk_mode_checkbox.isChecked():
                self.set_manual_mode()

    @QtCore.pyqtSlot(bool)
    def on_walk_mode_toggled(self, checked):
        if checked and self.animation_player.is_playing:
            self.animation_player.is_playing_changed.emit(False)
        self.gait_controller.set_active(checked)
        if checked:
            self.set_gait_mode()
        else:
            self.set_manual_mode()

    @QtCore.pyqtSlot(float, float)
    def on_joystick_moved(self, vx, vy):
        self._cmd_vx, self._cmd_vy = vx, vy
        self.gait_controller.set_command(vx, vy, self.turn_slider.value() / 100.0)

    @QtCore.pyqtSlot()
    def on_joystick_released(self):
        self._cmd_vx, self._cmd_vy = 0.0, 0.0
        self.gait_controller.set_command(0.0, 0.0, self.turn_slider.value() / 100.0)

    def on_turn_changed(self, value):
        self.gait_controller.set_command(self._cmd_vx, self._cmd_vy, value / 100.0)

    def on_height_changed(self, value):
        self.gait_controller.set_height(float(value))

    def on_leg_trim_changed(self, leg_index, value):
        self.gait_controller.set_leg_trim(leg_index, float(value))