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
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen(1)

        while True:
            print("Waiting for ESP32 connection...")
            self.conn, addr = server.accept()
            print(f"ESP32 connected: {addr}")

            while self.conn is not None:
                self.msleep(200)

            print("Connection lost, waiting for reconnect...")

    @pyqtSlot(list)
    def send_values(self, values):
        if self.conn is None:
            return

        if len(values) != 12:
            print(f"Expected 12 floats, got {len(values)}")
            return

        data = struct.pack('12f', *values)

        try:
            self.conn.sendall(data)
        except Exception as e:
            print(f"Send error: {type(e).__name__}: {e}")
            self.conn = None  