import socket
import struct
from PyQt5.QtCore import QThread, pyqtSignal, pyqtSlot


class SocketServer(QThread):

    send_data_signal = pyqtSignal(list)

    def __init__(self):
        super().__init__()

        self.host = "0.0.0.0"
        self.port = 5000
        self.conn = None

        self.send_data_signal.connect(self.send_values)

    def run(self):

        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind((self.host, self.port))
        server.listen(1)

        print("Waiting for ESP32 connection...")

        self.conn, addr = server.accept()
        print("ESP32 connected:", addr)

        while True:
            self.msleep(1)  # keep thread alive

    @pyqtSlot(list)
    def send_values(self, values):

        if self.conn is None:
            return

        if len(values) != 12:
            print("Expected 12 floats")
            return

        data = struct.pack('12f', *values)

        try:
            self.conn.sendall(data)
        except:
            print("Send error")