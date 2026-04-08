# Tracker.py

# — Central tracker that dynamically accepts and verifies peer registrations
# — Fixes the A2 issue: the tracker now contacts servers to verify claimed hashes

import socket
import threading

# Networking
from Networking.Message      import CMessage
from Networking.TCPTransport import CTCPTransport


class CTracker:
    """Threaded tracker that maps chunk-hashes to verified peer addresses."""

    # Constructor
    def __init__(self, a_host = "127.0.0.1", a_port = 5002):
        self.m_host          = a_host
        self.m_port          = a_port
        self.m_transport     = CTCPTransport()  # protocol
        self.m_peers         = {}               # hashmap -> set of (host, port)
        self.m_lock          = threading.Lock()
        self.m_running       = False
        self.m_server_socket = None
        self.m_on_log        = None

    # Lifecycle
    def Start(self):
        self.m_running       = True
        self.m_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        self.m_server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.m_server_socket.bind((self.m_host, self.m_port))
        self.m_server_socket.listen(50)
        self.m_server_socket.settimeout(1.0)

        self._Log(f"[TRACKER] Listening on {self.m_host}:{self.m_port}")

        while self.m_running:
            try:
                connection, address = self.m_server_socket.accept()
                threading.Thread(
                    target=self._HandleClient, args=(connection, address), daemon=True
                ).start()
            except socket.timeout:
                continue
            except OSError:
                break

        self.m_server_socket.close()

    def Stop(self):
        self.m_running = False

    # Internal

    def _Log(self, a_message):
        print(a_message)
        if self.m_on_log:
            self.m_on_log(a_message)

    def _HandleClient(self, a_connection, a_address):
        try:
            msg = self.m_transport.ReceiveMessage(a_connection)
            if not msg:
                return

            if msg.m_message_type == CMessage.REGISTER:
                self._HandleRegister(a_connection, msg)
            elif msg.m_message_type == CMessage.QUERY:
                self._HandleQuery(a_connection, msg)
        except Exception as e:
            self._Log(f"[TRACKER] Error handling {a_address}: {e}")
        finally:
            a_connection.close()

    # Registration with verification 

    def _HandleRegister(self, a_connection, a_msg):
        peer_host = a_msg.m_headers["peer_host"]
        peer_port = a_msg.m_headers["peer_port"]
        hashes    = a_msg.m_headers["hashes"]

        # Verify the peer actually holds these chunks
        verified = self._VerifyPeer(peer_host, peer_port, hashes)

        with self.m_lock:
            for h in verified:
                self.m_peers.setdefault(h, set()).add((peer_host, peer_port))

        response = CMessage(CMessage.QUERY_RESPONSE, {
            "status":   "registered",
            "verified": len(verified),
        })
        self.m_transport.SendMessage(a_connection, response)
        self._Log(
            f"[TRACKER] Registered {peer_host}:{peer_port} — "
            f"{len(verified)}/{len(hashes)} hashes verified"
        )

    def _VerifyPeer(self, a_host, a_port, a_hashes):
        """Connect to the peer and confirm it really has each claimed piece."""
        verified = []
        for h in a_hashes:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(5.0)
                s.connect((a_host, int(a_port)))

                self.m_transport.SendMessage(s, CMessage(CMessage.VERIFY, {"hash": h}))
                response = self.m_transport.ReceiveMessage(s)
                s.close()
                
                if response and response.m_message_type == CMessage.VERIFY_RESPONSE:
                    if response.m_headers.get("has_chunk"):
                        verified.append(h)
            except Exception as e:
                self._Log(f"[TRACKER] Verify failed {a_host}:{a_port} — {e}")
        return verified

    # Query

    def _HandleQuery(self, a_connection, a_msg):
        file_hash = a_msg.m_headers["hash"]
        with self.m_lock:
            peer_list = list(self.m_peers.get(file_hash, set()))

        response = CMessage(CMessage.QUERY_RESPONSE, {
            "hash":  file_hash,
            "peers": [{"host": h, "port": p} for h, p in peer_list],
        })
        self.m_transport.SendMessage(a_connection, response)
        self._Log(
            f"[TRACKER] Query {file_hash[:16]}... -> {len(peer_list)} peer(s)"
        )


if __name__ == "__main__":
    CTracker("127.0.0.1", 5002).Start()