# Message.py 
# — Binary message protocol for use in TCP and UDP transports

# Format: [4-byte big-endian length][JSON header \n][binary payload]

import struct
import json

class CMessage:
    """A single protocol message with typed header and optional binary payload."""

    # Message types
    REGISTER        = "REGISTER"
    QUERY           = "QUERY"
    QUERY_RESPONSE  = "QUERY_RESPONSE"
    REQUEST_CHUNK   = "REQUEST_CHUNK"
    CHUNK_DATA      = "CHUNK_DATA"
    CHUNK_NOT_FOUND = "CHUNK_NOT_FOUND"
    FLOOD           = "FLOOD"
    VERIFY          = "VERIFY"
    VERIFY_RESPONSE = "VERIFY_RESPONSE"

    # Constructor
    def __init__(self, a_message_type, a_headers = None, a_payload  = b""):
        self.m_message_type = a_message_type
        self.m_headers      = a_headers or {}
        self.m_payload      = a_payload

    def Encode(self):
        header_bytes = json.dumps(
            { "type": self.m_message_type, **self.m_headers }
        ).encode() + b"\n"

        body = header_bytes + self.m_payload

        return struct.pack("!I", len(body)) + body

    @staticmethod
    def Decode(a_data):
        header_end      = a_data.index(b"\n")

        # Constructor params
        header          = json.loads(a_data[:header_end])
        payload         = a_data[header_end + 1:]
        message_type    = header.pop("type")
        return CMessage(message_type, header, payload)