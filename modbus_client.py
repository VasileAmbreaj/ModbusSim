import os
import sys
import time
import struct
import socket
import logging
from typing import Union

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from .modbus_translator import ModbusTranslator
from .modbus_utils import ModbusResponse, ModbusException

logger = logging.getLogger(__file__)

# Type hints
Buffer = Union[bytes, bytearray]


class ModbusClient(object):
    def __init__(self, host='localhost', port=502, timeout=10):
        self.host = host
        self.port = port
        self.timeout = timeout

        self.socket: socket.socket = None

        # Client run parameters
        self.tid = 0  # Transaction ID
        self.function_code = None
        self.history = {}

    def __connect_socket(self):
        logger.info('Trying to connect to modbus server...')
        self.socket.connect((self.host, self.port))

    def __create_connection(self, restart=False, retry_times=5):
        """
        Creates or recreates the socket connection to the Modbus device.

        :param self: The instance of the Modbus client.
        :param restart: Whether to recreate the socket if it already exists (default is False).
        :param retry_times: Number of times to retry the connection.

        :return: True if the connection was successful, False otherwise.

        :raises socket.timeout: If a timeout occurs while connecting to the server.
        """

        for i in range(retry_times):
            try:
                if not self.socket:
                    logger.info('Created socket object.')
                    self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                elif restart:
                    logger.warning('Recreated socket object.')
                    self.socket.close()
                    self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                else:
                    return True

                # Add timeout to socket
                self.socket.settimeout(self.timeout)

                # Try to connect
                self.__connect_socket()

                return True

            except socket.timeout:
                logger.warning('Connection timed out. Retrying in 5 seconds...')
                time.sleep(5)
        else:
            logger.error('Failed to connect to modbus server. Exiting...')
            return False

    def __increment_tid(self):
        self.tid += 1
        return self.tid

    def __create_read_request(self, unit_id: int, start_address: int, read_length: int):
        """
        Builds a Modbus TCP request packet with automatic length calculation.

        :param self: The instance of the Modbus client.
        :param unit_id: The ID of the device (unit).
        :param start_address: The starting address to read from in the device.
        :param read_length: The number of registers to read.

        :return: A byte string representing the Modbus TCP request packet.
        """
        # Get transaction id
        transaction_id = self.__increment_tid()

        # Pack the body first to calculate its length
        body = struct.pack('>BHH', self.function_code, start_address, read_length)
        length = len(body) + 1  # Body length + 1 byte for Unit Identifier

        # Pack the header with the calculated length
        protocol_id = 0
        header = struct.pack('>HHHB', transaction_id, protocol_id, length, unit_id)

        return header + body

    def __handle_read_response(self, response: Buffer):
        """
        Handles the response from a Modbus read operation.

        :param self: The instance of the Modbus client.
        :param response: The response from the Modbus device.

        :return: A ModbusResponse object if the response is valid, otherwise None.

        :raises struct.error: If there's an error parsing the response.
        """
        try:
            # Check the minimal length for a valid response (header + 1 byte of data)
            if len(response) < 9:
                logger.error("Invalid response: Too short.")
                return None

            # Unpack header to check function code and byte count
            transaction_id, protocol_id, length, unit_id, function_code, byte_count = struct.unpack('>HHHBBB',
                                                                                                    response[:9])

            # Check for Modbus exception (error)
            if function_code >= 0x80:
                exception_code = struct.unpack('B', response[8:9])[0]
                logger.error(f"Modbus exception code: {exception_code}")
                return ModbusResponse(transaction_id=transaction_id, protocol_id=protocol_id, length=length,
                                      unit_id=unit_id, function_code=function_code, byte_count=byte_count,
                                      registers=ModbusException(exception_code))

            # Extract the data part which contains the register values
            register_data = response[9:]  # Start from byte after byte count
            num_registers = byte_count // 2
            format_string = '>' + 'H' * num_registers  # Format string for unpacking

            registers = list(struct.unpack(format_string, register_data))
            return ModbusResponse(transaction_id=transaction_id, protocol_id=protocol_id, length=length,
                                  unit_id=unit_id, function_code=function_code, byte_count=byte_count,
                                  registers=registers)
        except struct.error as e:
            logger.error(f"Failed to parse response: {e}")
            return None

    def __process_request(self, *, request: bytes, recv_len: int):
        """
        Process a Modbus request by sending it over the socket and receiving the response.

        :param self: The instance of the Modbus client.
        :param request: The Modbus request packet as bytes.
        :param recv_len: The length in bytes to receive from the socket.

        :return: The received response as bytes, or None if there's an error.
        """
        if self.__create_connection():
            logger.info('Processing request...')
            try:
                self.socket.send(request)
                response = self.socket.recv(recv_len)
                return response
            except Exception as e:
                logger.exception(f'Error while sending request, err: {e}')
        raise ConnectionError

    def __create_write_request(self, unit_id: int, start_address: int, packed_values: list[int]) -> bytes:
        """
        Create a Modbus TCP write request packet.

        :param unit_id: The ID of the device to write.
        :param start_address: The starting address of the registers to be written.
        :param packed_values: A list of 16-bit integer values representing the new register values.

        :return: The Modbus write request packet as bytes.
        """

        # Get transaction id
        transaction_id = self.__increment_tid()

        # Start building the data packet
        register_count = len(packed_values)
        byte_count = register_count * 2  # Two bytes per register

        if self.function_code == 0x06:
            # Function Code 6: Write Single Register

            # Length includes unit_id, function_code, output address, and output value
            total_length = 1 + 1 + 2 + 2
            body = struct.pack('>BHH', self.function_code, start_address, packed_values[0])
        elif self.function_code == 0x10:
            # Function Code 16: Write Multiple Registers

            # Length includes unit_id, function_code, starting address, quantity of registers, byte count, and register values
            total_length = 1 + 1 + 2 + 2 + 1 + byte_count
            body = struct.pack('>BHHB', self.function_code, start_address, register_count, byte_count)
            body += b''.join(struct.pack('>H', val) for val in packed_values)
        else:
            raise ValueError('Invalid function_code.')

        # Pack header
        protocol_id = 0
        header = struct.pack('>HHHB', transaction_id, protocol_id, total_length, unit_id)

        return header + body

    @staticmethod
    def __handle_write_response(response: Buffer) -> None:
        """
        Parses and checks the Modbus response to a write request for errors and confirmation.

        :param response: The response from the Modbus device.

        :return: An error message if an exception occurs, otherwise None.

        :raises Exception: If the function code in the response indicates an error.
        """
        if not response:
            logger.error("No response received from server.")
            return None
        try:
            # Unpack the header
            # transaction_id, protocol_id, length, unit_id = struct.unpack('>HHHB', response[:8])
            # Check if the function code in the response indicates an error

            print(response)

            function_code, = struct.unpack('B', response[8:9])
            if function_code > 0x80:
                error_code, = struct.unpack('B', response[9:10])
                logger.error(f"Error executing write: Exception code {error_code}")
                return None
            else:
                # Unpack the rest of the response if needed
                starting_address, num_of_registers = struct.unpack('>HH', response[8:12])
                logger.info(f"Write successful to {num_of_registers} registers starting at address {starting_address}.")
        except struct.error as e:
            logger.exception(f"Failed to parse response: {e}")

    def read_holding_registers(self, *, unit: int, start_address: int, read_length: int) -> Union[ModbusResponse, None]:
        """
        Reads holding registers from the Modbus device.

        :param self: The instance of the Modbus client.
        :param unit: The ID of the device (unit).
        :param start_address: The starting address to read from in the device.
        :param read_length: The number of registers to read.

        :return: A ModbusResponse object containing the read registers, or None if an unhandled error occurred.
        """

        # Set to correct function code
        self.function_code = 0x03

        # Create request
        request = self.__create_read_request(unit_id=unit, start_address=start_address, read_length=read_length)
        recv_len = 9 + read_length * 2

        # Get response
        response = self.__process_request(request=request, recv_len=recv_len)

        # Get registers
        read_pack = self.__handle_read_response(response)

        return read_pack

    def write_holding_registers(self, *, unit: int, start_address: int, data: Union[tuple, list]) -> bytes:
        """
        Writes holding registers to the Modbus device.

        :param self: The instance of the Modbus client.
        :param unit: The ID of the device (unit).
        :param start_address: The starting address to write to in the device.
        :param data: A list of integers or tuples containing integer and type information for writing to holding
        registers.

        :return: A ModbusResponse object containing the response from the Modbus device, or None if an error occurred.
        """
        # Set the correct function code
        if isinstance(data, tuple) and len(data) == 1 or (len(data) == 2 and 'int16' in data[1]):
            self.function_code = 0x06
        else:
            self.function_code = 0x10

        # Create packed values list
        packed_values = []
        for elem in data:
            if isinstance(elem, tuple):
                packed_values.extend(ModbusTranslator.convert_to_registers(*elem))
            else:
                packed_values.extend(ModbusTranslator.convert_to_registers(elem, type(elem)))

        # Create request
        request = self.__create_write_request(unit_id=unit, start_address=start_address, packed_values=packed_values)
        recv_len = 1024

        # Get response
        response = self.__process_request(request=request, recv_len=recv_len)
        self.__handle_write_response(response)
        return response


c = ModbusClient(host=socket.gethostbyname(socket.gethostname()))
# res = c.read_holding_registers(unit=1, start_address=344, read_length=4)
# print(ModbusTranslator.convert_from_registers(res.registers, float))

c.write_holding_registers(unit=1, start_address=3, data=(False,))
c.write_holding_registers(unit=1, start_address=3, data=(True,))

