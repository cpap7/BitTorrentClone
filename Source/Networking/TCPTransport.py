import struct


from .Message import CMessage

class CTCPTransport:
    # Description
    """Reliable, length-prefixed message exchange over a TCP socket."""

    def SendMessage(self, a_socket, a_message):
        a_socket.sendall(a_message.Encode())

    def ReceiveMessage(self, a_socket):
        length_data = self.ReceiveExact(a_socket, 4)
        if not length_data: # Validate that the message actually contains data 
            return None

        length = struct.unpack("!I", length_data)[0]
        
        body = self.ReceiveExact(a_socket, length)
        if not body:
            return None

        return CMessage.Decode(body)

    @staticmethod
    def ReceiveExact(a_socket, a_expected_size):
        data = b""
        while len(data) < a_expected_size:
            chunk = a_socket.recv(a_expected_size - len(data))

            if not chunk:
                return None
            data += chunk

        return data