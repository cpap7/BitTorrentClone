# Node.py

# — Unified node that acts as both client and server
# — Supports: chunk serving, partial downloads, flooding, tracker registration

import socket
import threading
import hashlib
import os
import uuid
import random

# Networking folder imports
from Networking.Message      import CMessage
from Networking.TCPTransport import CTCPTransport

# Local imports
from .TorrentFile             import CTorrentFile


class CNode:
    """A single network participant that can seed and leech torrent byte chunks"""
    
    # Constructor
    def __init__(self, a_host = "127.0.0.1", a_port = 5000, a_files_dir = "./Files/", a_download_dir = "./Downloads/", a_use_udp = False):
        self.m_host         = a_host
        self.m_port         = a_port
        self.m_files_dir    = a_files_dir
        self.m_download_dir = a_download_dir
        self.m_use_udp      = a_use_udp
        self.m_transport    = CTCPTransport()

        # Server state
        self.m_chunk_store   = {}   # hash -> bytes
        self.m_running       = False
        self.m_server_socket = None
        self.m_lock          = threading.Lock()

        # Flooding state
        self.m_known_peers    = set()   # (host, port) of other nodes
        self.m_seen_flood_ids = set()
        self.m_flood_ttl      = 3

        # Callbacks for the GUI layer
        self.m_on_log      = None
        self.m_on_progress = None

        os.makedirs(a_files_dir, exist_ok=True)
        os.makedirs(a_download_dir, exist_ok=True)

    # Logging 

    def _Log(self, a_message):
        print(a_message)
        if self.m_on_log:
            self.m_on_log(a_message)

    # Server side

    def _IndexFiles(self):
        """Hashes every file in the shared directory and load into memory"""
        for name in os.listdir(self.m_files_dir):
            path = os.path.join(self.m_files_dir, name)
            if not os.path.isfile(path):
                continue
            
            with open(path, "rb") as f:
                data = f.read()

            digest = hashlib.sha256(data).hexdigest()
            
            self.m_chunk_store[digest] = data
            self._Log(f"[NODE] Indexed {name} -> {digest[:16]}...")

    def StartServer(self):
        """Starts the TCP listener in a daemon thread"""
        self._IndexFiles()
        self.m_running       = True
        self.m_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        self.m_server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.m_server_socket.bind((self.m_host, self.m_port))
        self.m_server_socket.listen(50)
        self.m_server_socket.settimeout(1.0)

        self._Log(f"[NODE] Listening on {self.m_host}:{self.m_port}")
        thread = threading.Thread(target=self._ServerLoop, daemon=True)
        thread.start()
        return thread

    def StopServer(self):
        self.m_running = False
        if self.m_server_socket:
            self.m_server_socket.close()
        self._Log("[NODE] Server stopped")

    def _ServerLoop(self):
        while self.m_running:
            try:
                connection, address = self.m_server_socket.accept()
                threading.Thread(
                    target=self._HandleConnection, args=(connection, address), daemon=True
                ).start()
            except socket.timeout:
                continue
            except OSError:
                break

    def _HandleConnection(self, a_connection, a_address):
        try: # Perform different functions based on type of message received
            msg = self.m_transport.ReceiveMessage(a_connection)
            if not msg:
                return
            if msg.m_message_type == CMessage.REQUEST_CHUNK:
                self._SendChunk(a_connection, msg)
            elif msg.m_message_type == CMessage.VERIFY:
                self._HandleVerify(a_connection, msg)
            elif msg.m_message_type == CMessage.FLOOD:
                self._HandleFlood(a_connection, msg)
       
        except Exception as e:
            self._Log(f"[NODE] Error from {a_address}: {e}")
        
        finally:
            a_connection.close()

    def _SendChunk(self, a_connection, a_msg):
        h = a_msg.m_headers["hash"]
        with self.m_lock:
            data = self.m_chunk_store.get(h)
        if data:
            self._Log(f"[NODE] Serving chunk {h[:16]}... ({len(data)} B)")
            self.m_transport.SendMessage(
                a_connection, CMessage(CMessage.CHUNK_DATA, {"hash": h}, data)
            )
        else:
            self.m_transport.SendMessage(
                a_connection, CMessage(CMessage.CHUNK_NOT_FOUND, {"hash": h})
            )

    def _HandleVerify(self, a_connection, a_msg):
        h = a_msg.m_headers["hash"]
        self.m_transport.SendMessage(
            a_connection,
            CMessage(CMessage.VERIFY_RESPONSE, {
                "hash": h, "has_chunk": h in self.m_chunk_store
            }),
        )

    # Flooding

    def _HandleFlood(self, a_connection, a_msg):
        flood_id = a_msg.m_headers["flood_id"]
        if flood_id in self.m_seen_flood_ids:
            return
        self.m_seen_flood_ids.add(flood_id)

        h      = a_msg.m_headers["hash"]
        origin = (a_msg.m_headers["origin_host"], a_msg.m_headers["origin_port"])
        ttl    = a_msg.m_headers["ttl"]

        self.m_known_peers.add(origin)

        if h in self.m_chunk_store:
            self.m_transport.SendMessage(a_connection, CMessage(
                CMessage.QUERY_RESPONSE,
                {"hash": h, "peers": [{"host": self.m_host, "port": self.m_port}]},
            ))

        if ttl > 0:
            self._ForwardFlood(flood_id, h, origin[0], origin[1], ttl - 1)

    def _ForwardFlood(self, a_flood_id, a_chunk_hash, a_origin_host, a_origin_port, a_ttl):
        for ph, pp in list(self.m_known_peers): # Loop through cached set of peer hosts & ports
            if (ph, pp) == (self.m_host, self.m_port):
                continue
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(2.0)
                s.connect((ph, int(pp)))
                self.m_transport.SendMessage(s, CMessage(CMessage.FLOOD, {
                    "flood_id":    a_flood_id,
                    "hash":        a_chunk_hash,
                    "origin_host": a_origin_host,
                    "origin_port": a_origin_port,
                    "ttl":         a_ttl,
                }))
                s.close()
            except Exception:
                pass

    # Client side: tracker interaction

    def RegisterWithTracker(self, a_tracker_host, a_tracker_port):
        """Registers every local chunk hash with the tracker"""
        hashes = list(self.m_chunk_store.keys())
        if not hashes:
            self._Log("[NODE] No chunks to register")
            return

        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((a_tracker_host, int(a_tracker_port)))

            self.m_transport.SendMessage(s, CMessage(CMessage.REGISTER, {
                "peer_host": self.m_host,
                "peer_port": self.m_port,
                "hashes":    hashes,
            }))

            resp = self.m_transport.ReceiveMessage(s)
            s.close()
            if resp:
                self._Log(f"[NODE] Registered with tracker: {resp.m_headers}")

        except Exception as e:
            self._Log(f"[NODE] Tracker registration failed: {e}")

    def QueryTracker(self, a_tracker_host, a_tracker_port, a_chunk_hash):
        """Asks the tracker which peers hold a given chunk"""

        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((a_tracker_host, int(a_tracker_port)))

            self.m_transport.SendMessage(s, CMessage(CMessage.QUERY, {"hash": a_chunk_hash}))

            resp = self.m_transport.ReceiveMessage(s)
            s.close()

            if resp and resp.m_headers.get("peers"):
                peers = [(p["host"], p["port"]) for p in resp.m_headers["peers"]]
                self._Log(f"[NODE] {len(peers)} peer(s) for {a_chunk_hash[:16]}...")
                return peers

            self._Log(f"[NODE] No peers for {a_chunk_hash[:16]}...")

            return []

        except Exception as e:
            self._Log(f"[NODE] Tracker query failed: {e}")
            return []

    # Client side: partial chunk download

    def DownloadChunk(self, a_peer_host, a_peer_port, a_chunk_hash):
        """Downloads and verifies a single chunk from a peer"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(10.0)
            s.connect((a_peer_host, int(a_peer_port)))

            self.m_transport.SendMessage(
                s, CMessage(CMessage.REQUEST_CHUNK, {"hash": a_chunk_hash})
            )

            resp = self.m_transport.ReceiveMessage(s)
            s.close()

            if resp and resp.m_message_type == CMessage.CHUNK_DATA:

                if hashlib.sha256(resp.m_payload).hexdigest() == a_chunk_hash:
                    with self.m_lock:
                        self.m_chunk_store[a_chunk_hash] = resp.m_payload
                    self._Log(
                        f"[NODE] Chunk {a_chunk_hash[:16]}... "
                        f"({len(resp.m_payload)} B)"
                    )

                    return resp.m_payload
                self._Log(f"[NODE] Hash mismatch for {a_chunk_hash[:16]}...")

            return None

        except Exception as e:
            self._Log(f"[NODE] Download from {a_peer_host}:{a_peer_port} failed: {e}")
            return None

    def DownloadTorrent(self, a_torrent, a_progress_callback = None):

        """Download every chunk listed in a CTorrentFile from multiple peers."""
        all_data = {}
        total    = len(a_torrent.m_chunks)

        for idx, chunk_hash in enumerate(a_torrent.m_chunks):
            # Already have it locally?
            if chunk_hash in self.m_chunk_store:
                all_data[idx] = self.m_chunk_store[chunk_hash]
                self._Log(f"[NODE] Chunk {idx + 1}/{total} - local cache hit")
                if a_progress_callback:
                    a_progress_callback(idx + 1, total)
                continue

            # Ask the tracker
            peers = self.QueryTracker(
                a_torrent.m_tracker_host, a_torrent.m_tracker_port, chunk_hash
            )

            # Fall back to flooding
            if not peers and self.m_known_peers:
                self._Log(f"[NODE] Flooding for {chunk_hash[:16]}...")
                self._ForwardFlood(
                    str(uuid.uuid4()), chunk_hash,
                    self.m_host, self.m_port, self.m_flood_ttl,
                )

            # Try each peer in random order (load-balancing)
            random.shuffle(peers)
            downloaded = False
            for ph, pp in peers:
                data = self.DownloadChunk(ph, pp, chunk_hash)
                if data:
                    all_data[idx] = data
                    downloaded    = True
                    break

            if not downloaded:
                self._Log(f"[NODE] FAILED chunk {idx + 1}/{total}")
                return None

            if a_progress_callback:
                a_progress_callback(idx + 1, total)

        # Reassemble
        out_path = os.path.join(self.m_download_dir, a_torrent.m_file_name)
        with open(out_path, "wb") as f:
            for i in range(total):
                f.write(all_data[i])
        self._Log(f"[NODE] File assembled -> {out_path}")
        return out_path


if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    
    node = CNode(a_host = "127.0.0.1", a_port = port)
    node.StartServer()
    node.RegisterWithTracker("127.0.0.1", 5002)

    input("Press Enter to stop...\n")
    node.StopServer()