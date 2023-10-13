import socket
import threading
import struct
import random

# Global variable to keep track of the last double value sent
last_double_value = 0.0


def float_to_modbus(value):
    byte_array = struct.pack('>f', value)
    high_word = struct.unpack('>H', byte_array[0:2])[0]
    low_word = struct.unpack('>H', byte_array[2:4])[0]
    return high_word, low_word


def double_to_modbus(value):
    byte_array = struct.pack('>d', value)
    word1 = struct.unpack('>H', byte_array[0:2])[0]
    word2 = struct.unpack('>H', byte_array[2:4])[0]
    word3 = struct.unpack('>H', byte_array[4:6])[0]
    word4 = struct.unpack('>H', byte_array[6:8])[0]
    return word1, word2, word3, word4


def handle_client(client_socket, config_dict):
    global last_double_value

    while True:
        try:
            request = client_socket.recv(1024)
            if not request:
                print("No data received, closing connection")
                break

            # Parse MBAP Header and PDU
            transaction_id, protocol_id, length, unit_id, function_code, starting_address, quantity_of_registers = struct.unpack(
                '>HHHBBHH', request)

            if function_code == 0x03:
                data = bytearray()

                # Determine the configuration for the starting address
                for address, config in sorted(config_dict.items(), reverse=True):
                    if starting_address >= address:
                        var_type, min_val, max_val = config
                        break

                if var_type == 'float32':
                    num_floats = quantity_of_registers // 2
                    for _ in range(num_floats):
                        random_value = random.uniform(min_val, max_val)
                        high_word, low_word = float_to_modbus(random_value)
                        data.extend(struct.pack('>HH', high_word, low_word))
                elif var_type == 'double':
                    num_doubles = quantity_of_registers // 4
                    for _ in range(num_doubles):
                        if max_val == 'increment':
                            last_double_value += float(random.randint(0, 1))
                            value = last_double_value
                        else:
                            value = random.uniform(min_val, max_val)
                        words = double_to_modbus(value)
                        data.extend(struct.pack('>HHHH', *words))

                byte_count = len(data)
                response = struct.pack(f'>HHHBBB{byte_count}s', transaction_id, protocol_id, 3 + byte_count, unit_id,
                                       function_code, byte_count, data)
                client_socket.send(response)
                print(
                    f"TID = {transaction_id}, ID= {unit_id}, Fun.Code= {function_code}, Address= {starting_address}, Length= {quantity_of_registers}\n--------")

            else:
                print(f"Function Code {function_code} Not Supported")

        except Exception as e:
            print(f"Error: {e}")
            break

    client_socket.close()
    print("Connection closed")


def create_server(config_dict, host='127.0.0.1', port=502):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((host, port))
    server.listen()
    print("Server is listening on", (host, port))

    while True:
        client_socket, client_address = server.accept()
        print(f"Connection from {client_address}")
        client_thread = threading.Thread(target=handle_client, args=(client_socket, config_dict))
        client_thread.start()


# Example usage
config_dict = {
    2999: ['float32', 0, 20],
    3019: ['float32', 320, 400],
    3053: ['float32', 15, 45],
    3083: ['float32', 0, 1],
    3109: ['float32', 55, 60],
    3200: ['double', 0, 'increment']
}
create_server(config_dict)
