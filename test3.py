import socket
import struct
import random
import _thread


def float_to_modbus(value):
    # Convert the float32 value to a byte array
    byte_array = struct.pack('>f', value)
    # Split the byte array into two 16-bit integers
    high_word = struct.unpack('>H', byte_array[0:2])[0]
    low_word = struct.unpack('>H', byte_array[2:4])[0]
    return high_word, low_word


def process_request(request):
    # Check if the request is at least 12 bytes long (7-byte MBAP header + 5-byte PDU)
    if len(request) < 12:
        print(f"Invalid request length: {len(request)}")
        return b''

    # Unpack the MBAP header and PDU
    transaction_id, protocol_id, length, unit_id, function_code, starting_address, quantity_of_registers = struct.unpack(
        '>HHHBBHH', request)
    print(f'Received: len:{length}, unit ID:{unit_id}, function code:{function_code}, starting address: {starting_address}, quantity: {quantity_of_registers}')

    # Check if the function code is for reading holding registers
    if function_code == 0x03:
        # Generate a random float32 value
        random_value = random.uniform(0, 500)
        # Convert the float32 value to Modbus 2x16-bit format
        high_word, low_word = float_to_modbus(random_value)

        # Create a Modbus response
        # The response format is:
        # - MBAP header (keeping the same transaction_id, protocol_id, and unit_id)
        # - Function Code (1 byte)
        # - Byte count (1 byte)
        # - Data (2x16-bit = 4 bytes)
        response = struct.pack('>HHHBBBHH', transaction_id, protocol_id, 7, unit_id, function_code, 0x04, high_word,
                               low_word)
        return response
    else:
        print(f"Unsupported function code: {function_code}")
        # For unsupported function codes, return a Modbus exception response
        # Exception code 0x01 (Illegal Function)
        response = struct.pack('>HHHBBB', transaction_id, protocol_id, 3, unit_id, function_code + 0x80, 0x01)
        return response


def handle_client(client_socket):
    while True:
        request = client_socket.recv(2048)
        if not request:
            print("No data received, closing connection")
            break
        response = process_request(request)
        client_socket.send(response)
    client_socket.close()


def create_server(host='127.0.0.1', port=502):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((host, port))
    server.listen()
    return server


server = create_server()

while True:
    client_socket, client_address = server.accept()
    print(f"Connection from {client_address}")
    # Create a new thread to handle this client
    _thread.start_new_thread(handle_client, (client_socket, ))
