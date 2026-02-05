import sys
from PyQt5 import QtWidgets
from robot import Robot
from main_window import MainWindow


if __name__ == "__main__":
    robot = Robot(length=215,width=179,height=30,upper_leg_len=118,lower_leg_len=120)
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow(robot=robot)
    window.show()
    sys.exit(app.exec_())
