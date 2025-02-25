import struct
import asyncio
import logging
import socket
from typing import Union
from asyncio import StreamReader, StreamWriter

from modbus_translator import ModbusTranslator
from modbus_utils import ModbusResponse, ModbusException
from config_logger import config_logger

logger = config_logger(logger_name="AsyncModbusClient", enable_debug=True, enable_colors=True)

# Type hints
Buffer = Union[bytes, bytearray]

class AsyncModbusClient:
    def __init__(self, host='localhost', port=502, timeout=10):
        self.host = host
        self.port = port
        self.timeout = timeout

        self.reader: StreamReader = None
        self.writer: StreamWriter = None

        # Client run parameters
        self.tid = 0  # Transaction ID
        self.history = {}

    async def __connect_socket(self):
        logger.info('Trying to connect to modbus server...')
        self.reader, self.writer = await asyncio.open_connection(self.host, self.port)
        
    async def __create_connection(self, restart=False, retry_times=5):
        """
        Creates or recreates the socket connection to the Modbus device.
        """
        for i in range(retry_times):
            try:
                if not self.writer:
                    logger.info('Created socket object.')
                    await self.__connect_socket()
                elif restart:
                    logger.warning('Recreated socket object.')
                    self.writer.close()
                    await self.writer.wait_closed()
                    await self.__connect_socket()
                else:
                    return True

                return True

            except (asyncio.TimeoutError, OSError) as e:
                logger.warning(f'Connection failed: {e}. Retrying in 5 seconds...')
                await asyncio.sleep(5)
        else:
            logger.error('Failed to connect to modbus server. Exiting...')
            return False

    def __increment_tid(self):
        self.tid += 1
        return self.tid

    def __create_read_request(self, unit_id: int, start_address: int, read_length: int, function_code: hex):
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
        body = struct.pack('>BHH', function_code, start_address, read_length)
        length = len(body) + 1
        
        # Pack the header with the calculated length
        protocol_id = 0
        header = struct.pack('>HHHB', transaction_id, protocol_id, length, unit_id)
        
        # Save to history
        self.history[transaction_id] = header + body
        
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
            transaction_id, protocol_id, length, unit_id, function_code, byte_count = struct.unpack('>HHHBBB', response[:9])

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
            
            # Remove from history
            self.history.pop(transaction_id)
            
        except struct.error as e:
            logger.error(f"Failed to parse response: {e}")
            return None

    async def __process_request(self, *, request: bytes, recv_len: int):
        """
        Process a Modbus request by sending it over the socket and receiving the response.
        
        :param self: The instance of the Modbus client.
        :param request: The Modbus request packet as bytes.
        :param recv_len: The length in bytes to receive from the socket.

        :return: The received response as bytes, or None if there's an error.
        """
        if await self.__create_connection():
            logger.info('Processing request...')
            try:
                self.writer.write(request)
                await self.writer.drain()
                response = await self.reader.read(recv_len)
                return response
            except Exception as e:
                logger.exception(f'Error while sending request, err: {e}')
        raise ConnectionError

    def __create_write_request(self, unit_id: int, start_address: int, packed_values: list[int], function_code: hex) -> bytes:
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
        byte_count = register_count * 2   # Two bytes per register

        if function_code == 0x06:
            # Function Code 6: Write Single Register

            # Length includes unit_id, function_code, output address, and output value
            total_length = 1 + 1 + 2 + 2
            body = struct.pack('>BHH', function_code, start_address, packed_values[0])
        elif function_code == 0x10:
            # Function Code 16: Write Multiple Registers

            # Length includes unit_id, function_code, starting address, quantity of registers, byte count, and register values
            total_length = 1 + 1 + 2 + 2 + 1 + byte_count
            body = struct.pack('>BHHB', function_code, start_address, register_count, byte_count)
            body += b''.join(struct.pack('>H', val) for val in packed_values)
        else:
            raise ValueError('Invalid function_code.')

        # Pack header
        protocol_id = 0
        header = struct.pack('>HHHB', transaction_id, protocol_id, total_length, unit_id)
        
        # Save to history
        self.history[transaction_id] = header + body
        
        return header + body

    def __handle_write_response(self, response: Buffer) -> None:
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
            transaction_id, protocol_id, length, unit_id = struct.unpack('>HHHB', response[:7])

            # Check if the function code in the response indicates an error
            # transaction_id = struct.unpack('>H', bytes(response[0]))
            
            function_code, = struct.unpack('B', response[8:9])
            if function_code > 0x80:
                error_code, = struct.unpack('B', response[9:10])
                logger.error(f"Error executing write: Exception code {error_code}")
                return None
            else:
                # Unpack the rest of the response if needed
                starting_address, num_of_registers = struct.unpack('>HH', response[8:12])
                logger.info(f"Write successful to {num_of_registers} registers starting at address {starting_address}.")
            
            # Remove from history
            self.history.pop(transaction_id)
        except struct.error as e:
            logger.exception(f"Failed to parse response: {e}")

    async def read_holding_registers(self, *, unit: int, start_address: int, read_length: int) -> Union[ModbusResponse, None]:
        """
        Reads holding registers from the Modbus device.
        
        :param self: The instance of the Modbus client.
        :param unit: The ID of the device (unit).
        :param start_address: The starting address to read from in the device.
        :param read_length: The number of registers to read.

        :return: A ModbusResponse object containing the read registers, or None if an unhandled error occurred.
        """
        
        # Set to correct function code
        function_code = 0x03
        
        # Create request
        request = self.__create_read_request(unit_id=unit, start_address=start_address, read_length=read_length,
                                             function_code=function_code)
        recv_len = 9 + read_length * 2
        
        # Get response
        response = await self.__process_request(request=request, recv_len=recv_len)
        
        # Get registers
        read_pack = self.__handle_read_response(response)
        
        return read_pack

    async def read_input_registers(self, *, unit: int, start_address: int, read_length: int) -> Union[ModbusResponse, None]:
        """
        Reads input registers from the Modbus device.
        
        :param self: The instance of the Modbus client.
        :param unit: The ID of the device (unit).
        :param start_address: The starting address to read from in the device.
        :param read_length: The number of registers to read.

        :return: A ModbusResponse object containing the read registers, or None if an unhandled error occurred.

        """
        # Set to correct function code
        function_code = 0x04
        
        # Create request
        request = self.__create_read_request(unit_id=unit, start_address=start_address, read_length=read_length, 
                                             function_code=function_code)
        recv_len = 9 + read_length * 2
        
        # Get response
        response = await self.__process_request(request=request, recv_len=recv_len)
        
        # Get registers
        read_pack = self.__handle_read_response(response)
        
        return read_pack
    
    async def write_holding_registers(self, *, unit: int, start_address: int, data: Union[tuple, list]) -> bytes:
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
            function_code = 0x06
        else:
            function_code = 0x10

        # Create packed values list
        packed_values = []
        for elem in data:
            if isinstance(elem, tuple):
                packed_values.extend(ModbusTranslator.convert_to_registers(*elem))
            else:
                packed_values.extend(ModbusTranslator.convert_to_registers(elem, type(elem)))

        # Create request
        request = self.__create_write_request(unit_id=unit, start_address=start_address, packed_values=packed_values,
                                              function_code=function_code)
        recv_len = 1024
        
        # Get response
        response = await self.__process_request(request=request, recv_len=recv_len)
        self.__handle_write_response(response)
        return response


import signal
import time

def handle_termination(*args, **kwargs):
    global stop_event

    stop_event=True

signal.signal(signal.SIGINT, handle_termination)

stop_event=False

async def main():
    c = AsyncModbusClient(host=socket.gethostbyname(socket.gethostname()))
    while not stop_event:
        await c.write_holding_registers(unit=1, start_address=3, data=(False,))
        time.sleep(1)
        await c.write_holding_registers(unit=1, start_address=3, data=(True,))
        time.sleep(2)

if __name__ == "__main__":
    asyncio.run(main())
