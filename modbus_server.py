import socket
import struct
import threading
import logging
from typing import Union

from oauthlib.oauth2.rfc6749.utils import host_from_uri

from modbus_translator import ModbusTranslator
from config_logger import config_logger

logger = config_logger(logger_name="ServerLogger", enable_debug=True, enable_colors=True)

# Type Hinting
Buffer = Union[bytes, bytearray]


class ModbusServer(object):
    def __init__(self, host=socket.gethostbyname(socket.gethostname()), port=502):
        self.host = host
        self.port = port

        self.registers_map: dict = {}
        self.register_values: dict = {}
        self.register_memory: dict = {}

    def configure_server(self, registers_map: dict, register_values: dict) -> None:
        """
        Configure the Modbus Server with provided register map and values.

        :param registers_map: A dictionary mapping addresses to data types.
        :param register_values: A dictionary mapping addresses to initial values.
        """
        self.registers_map = registers_map  # address: (data_type)
        self.register_values = register_values  # address: (value)
        self.__create_register_memory()

    def __create_register_memory(self) -> None:
        """
        Initializes the register memory by creating a dictionary mapping
        Modbus addresses to their corresponding values, which are then converted
        into Modbus registers (uint16) and stored in the register memory.
        """
        addressed = sorted(self.registers_map.keys(), key=lambda x: int(x))
        for address in addressed:
            _value = self.register_values[address]
            _type = self.registers_map[address]

            try:
                reg = ModbusTranslator.convert_to_registers(_value, _type)
            except Exception as e:
                print(address, _value, _type)
                raise e

            addr = int(address)

            while reg:
                self.register_memory[str(addr)] = reg.pop(0)
                addr += 1

    def __handle_read_request(self, starting_address: int, quantity_of_registers: int) -> Buffer:
        """
        Handles read requests from clients. This function reads a specified number of registers
        starting from the given address and returns them as a byte array.

        :param: starting_address: The address to start reading from.
        :param quantity_of_registers: The number of registers to read.

        :returns: bytearray: A byte array containing the read register values.
        """

        registers = bytearray()
        for address in range(starting_address, starting_address + quantity_of_registers):
            address_str = str(address)
            # Fetch the register value, defaulting to 0 if not found
            register_value = self.register_memory.get(address_str, 0)

            # Pack the register value as 16 bits (2 bytes), big-endian format
            packed_register_value = struct.pack('>H', register_value)
            registers.extend(packed_register_value)

        return registers

    def __convert_back_to_values_human_readable(self, starting_address: int, quantity_of_registers: int,
                                                registers: Buffer) -> None:
        """
        Converts the read register values back to human-readable values based on the register map types.

        :param starting_address: The address to start converting from.
        :param quantity_of_registers: The number of registers to convert.
        :param registers: A buffer containing the read register values.

        :raises ValueError: If an invalid register type is encountered in the register map.

        :return: None
        """
        addresses = list(range(starting_address, starting_address + quantity_of_registers))

        skip_counter = 0
        for index, address in enumerate(addresses):
            if skip_counter > 0:
                skip_counter -= 1
                continue

            address_str = str(address)

            _type = self.registers_map.get(address_str)

            if not _type:
                continue

            if '16' in _type:
                skip_counter = 0
            elif '32' in _type:
                skip_counter = 1
            elif '64' in _type:
                skip_counter = 3

            self.register_values[address_str] = ModbusTranslator.convert_from_registers(
                registers[index: index + skip_counter + 1], _type)

    def __handle_write_single_register(self, address: int, value: int):
        """
        Handles write requests from clients. This function writes a single register at the specified address with the
        given value.

        :param address: The address of the register to be written.
        :param value: The new value for the register.

        Raises:
            ValueError: If the provided address or value is invalid.
        """
        if address not in self.registers_map:
            raise ValueError(f"Address {address} is not a valid register address")

        self.register_memory[str(address)] = value
        logger.info(f"Write single register at address {address} with value {value}")

    def __handle_write_multiple_registers(self, starting_address: int, quantity_of_registers: int,
                                          values: list[int]) -> None:
        """
        Handles write requests from clients. This function writes a specified number of registers
        starting from the given address with the provided values.

        :param:starting_address: The address to start writing from.
        :param quantity_of_registers: The number of registers to write.
        :param values: A list of integer values to be written.
        """
        for i in range(quantity_of_registers):
            address = starting_address + i
            self.register_memory[str(address)] = values[i]
            logger.info(f"Write register at address {address} with value {values[i]}")

    def handle_client(self, client_socket: socket.socket):
        """
        Handles a single client connection. This function reads Modbus requests from the client,
        parses them, and sends responses back.

        :param client_socket: The socket object used for communication with the client.
        """
        # Main loop to handle incoming requests
        while True:
            request = client_socket.recv(1024)
            if not request:
                # If no data is received, break out of the loop
                logger.warning("No data received, closing connection")
                break

            # Parse MBAP Header and PDU
            transaction_id, protocol_id, length, unit_id, function_code = struct.unpack('>HHHBB', request[:8])

            if function_code == 0x03:
                # Handle Read Holding Registers
                _, _, _, _, _, starting_address, quantity_of_registers = struct.unpack('>HHHBBHH', request)

                # Create registers list
                # print(starting_address, quantity_of_registers)
                registers = self.__handle_read_request(starting_address, quantity_of_registers)

                byte_count = len(registers)
                response = struct.pack(f'>HHHBBB{byte_count}s', transaction_id, protocol_id, 3 + byte_count,
                                       unit_id, function_code, byte_count, registers)
                client_socket.send(response)
                logger.info(f"TID = {transaction_id}, ID= {unit_id}, Fun.Code= {function_code}, "
                            f"Address= {starting_address}, Length= {quantity_of_registers}\n--------")
            elif function_code == 0x06:
                # Handle Write Single Holding Register
                starting_address, value = struct.unpack('>HH', request[8:])
                self.__handle_write_single_register(starting_address, value)

                # Send action executed acknowledgement
                response = struct.pack('>HHHBBHH', transaction_id, protocol_id, 6, unit_id, function_code,
                                       starting_address, value)
                client_socket.send(response)

            elif function_code == 0x10:
                # Handle Write Multiple Holding Register
                _, starting_address, quantity_of_registers, byte_count = struct.unpack('>HHHB', request[8:12])
                values = struct.unpack(f'>{quantity_of_registers}H', request[12:12 + 2 * quantity_of_registers])
                self.__handle_write_multiple_registers(starting_address, quantity_of_registers, values)

                # Send action executed acknowledgement
                response = struct.pack('>HHHBBHH', transaction_id, protocol_id, 6, unit_id, function_code,
                                       starting_address, quantity_of_registers)
                client_socket.send(response)
            else:
                logger.warning(f"Function Code {function_code} Not Supported")

    def create_server(self):
        """Creates and starts the Modbus server."""
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind((self.host, self.port))
        server.listen()
        logger.info(f"Server is listening on {self.host}:{self.port}")

        while True:
            client_socket, client_address = server.accept()
            # print(client_address)
            logger.info(f"Connection from {client_address}")
            client_thread = threading.Thread(target=self.handle_client, args=(client_socket,))
            client_thread.start()


import sys

hostname = None
if len(sys.argv) > 1:
    hostname = sys.argv[1]

server = ModbusServer(host=hostname)

reg_map = {
    3: "bool",
}

reg_values = {
    3: True
}

server.configure_server(registers_map=reg_map, register_values=reg_values)

server.create_server()
