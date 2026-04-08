
from .Message import CMessage

class CUDPTransport:
    """Best-effort datagram message exchange (single-datagram messages)"""

    MAX_UDP_BYTE_SIZE = 65507

    def SendMessage(self, a_socket, a_message, a_address = None):
        raw     = a_message.Encode()
        payload = raw[4:]  # Strip length prefix, since it will not be needed for datagrams

        if a_address:
            a_socket.sendto(payload, a_address)
        else:
            a_socket.send(payload)

    def ReceiveMessage(self, a_socket):
        data, address = a_socket.recvfrom(self.MAX_UDP_BYTE_SIZE)
        return CMessage.Decode(data), address