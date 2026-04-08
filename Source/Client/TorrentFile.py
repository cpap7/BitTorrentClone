# For .torrent file creation, serialization (saving) & loading
# Uses JSON format w/ SHA-256 hashes

import json
import hashlib
import os

class CTorrentFile:
    """Represents a .torrent-style metadata file containing SHA-256 chunk hashes."""

    # Constructor
    def __init__(self, a_file_name = "", a_chunk_length = 4096, a_tracker_host = "127.0.0.1", a_tracker_port = 5002):
        self.m_file_name    = a_file_name
        self.m_chunk_length = a_chunk_length
        self.m_tracker_host = a_tracker_host
        self.m_tracker_port = a_tracker_port
        self.m_chunks = []  # list of SHA-256 hex digest strings

    # Factory
    @staticmethod
    def CreateFromFile(a_file_path, a_chunk_length = 4096, a_tracker_host = "127.0.0.1", a_tracker_port = 5002):
        """Splits a file into fixed-size chunks, and compute SHA-256 for each."""
        torrent_file = CTorrentFile(
            a_file_name       = os.path.basename(a_file_path),
            a_chunk_length    = a_chunk_length,
            a_tracker_host    = a_tracker_host,
            a_tracker_port    = a_tracker_port,
        )

        with open(a_file_path, "rb") as f:
            while True:
                chunk = f.read(a_chunk_length)
                if not chunk:
                    break
                torrent_file.m_chunks.append(hashlib.sha256(chunk).hexdigest())
        return torrent_file

    # Disk I/O (json)
    def Serialize(self, a_path):
        """Serializes to a JSON .torrent file."""
        data = {
            "file_name":    self.m_file_name,
            "chunk_length": self.m_chunk_length,
            "tracker_host": self.m_tracker_host,
            "tracker_port": self.m_tracker_port,
            "chunks":       self.m_chunks,
        }
        with open(a_path, "w") as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def Deserialize(a_path):
        """Deserializes a JSON .torrent file."""
        with open(a_path, "r") as f:
            data = json.load(f)
        torrent_file = CTorrentFile(
            a_file_name    = data["file_name"],
            a_chunk_length = data["chunk_length"],
            a_tracker_host = data["tracker_host"],
            a_tracker_port = data["tracker_port"],
        )
        torrent_file.m_chunks = data["chunks"]
        return torrent_file




