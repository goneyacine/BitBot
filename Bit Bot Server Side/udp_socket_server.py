"""
udp_socket_server.py

UDP replacement for socket_server.SocketServer. Same public interface
(send_data_signal = pyqtSignal(list), connected internally to
send_values) so it's a drop-in swap in main_window.py -- just change the
import and the instantiation.

Why UDP instead of TCP for this stream: every packet is a complete pose,
so an old one arriving late is worse than useless -- it's actively wrong
to apply. TCP's retransmit-on-loss guarantees ordered, complete delivery
but stalls every packet behind a lost one (head-of-line blocking) --
on a live control loop that means applying a burst of stale poses right
after a stutter, instead of just skipping the lost packet and moving on
to the current one. UDP just drops what's lost and delivers what
arrives -- exactly "last command wins," which is what this stream
actually needs.

Packet formats (must match src/main.cpp exactly):
  Python -> ESP32 (pose):       1 byte seq + 12 x float32 little-endian = 49 bytes
  ESP32  -> Python (heartbeat): any small datagram; contents are ignored,
                                 arrival itself is the signal

UDP has no "connection," so the ESP32 announces itself with periodic
heartbeat packets; this module treats any inbound datagram as "the
ESP32 is alive at this address" and times out the peer the same way the
old TCP server detected a dropped connection.
"""

import socket
import struct
import time
from PyQt5.QtCore import QThread, pyqtSignal, pyqtSlot


class UDPSocketServer(QThread):

    send_data_signal = pyqtSignal(list)

    PEER_TIMEOUT_S = 1.5  # no heartbeat/packet from the ESP32 in this long -> treat as disconnected

    def __init__(self, host="0.0.0.0", port=5000):
        super().__init__()
        self.host = host
        self.port = port
        self.sock = None
        self.peer_addr = None
        self._last_heartbeat = 0.0
        self._seq = 0
        self.send_data_signal.connect(self.send_values)

    def run(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((self.host, self.port))
        self.sock.settimeout(0.5)  # periodic wake-up so a stale peer still gets noticed

        connected = False
        print("Waiting for ESP32...")

        while True:
            try:
                _, addr = self.sock.recvfrom(64)
                self.peer_addr = addr
                self._last_heartbeat = time.monotonic()
                if not connected:
                    connected = True
                    print(f"ESP32 connected: {addr}")
            except socket.timeout:
                pass
            except OSError as e:
                print(f"Receive error: {type(e).__name__}: {e}")

            if connected and (time.monotonic() - self._last_heartbeat > self.PEER_TIMEOUT_S):
                connected = False
                self.peer_addr = None
                print("Connection lost, waiting for reconnect...")

    @pyqtSlot(list)
    def send_values(self, values):
        if self.sock is None or self.peer_addr is None:
            return  # no known ESP32 address yet (or it timed out) -- drop, don't queue

        if len(values) != 12:
            print(f"Expected 12 floats, got {len(values)}")
            return

        data = struct.pack('<B12f', self._seq, *values)
        self._seq = (self._seq + 1) % 256

        try:
            self.sock.sendto(data, self.peer_addr)
        except OSError as e:
            print(f"Send error: {type(e).__name__}: {e}")
