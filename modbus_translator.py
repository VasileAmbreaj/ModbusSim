import struct
import logging

logger = logging.getLogger(__file__)


class ModbusTranslator(object):

    @staticmethod
    def float32_to_registers(value):
        """ Convert a 32-bit float (float32) to two 16-bit integers """
        packed = struct.pack('<f', value)
        return list(struct.unpack('<HH', packed))

    @staticmethod
    def float64_to_registers(value):
        """ Convert a 64-bit float (float64) to four 16-bit integers """
        packed = struct.pack('<d', value)
        return list(struct.unpack('<HHHH', packed))

    @staticmethod
    def int16_to_registers(value):
        """ Convert a 16-bit integer (int16) to one 16-bit integer """
        packed = struct.pack('<h', value)
        return list(struct.unpack('<H', packed))

    @staticmethod
    def int32_to_registers(value):
        """ Convert a 32-bit integer (int32) to two 16-bit integers """
        packed = struct.pack('<i', value)
        return list(struct.unpack('<HH', packed))

    @staticmethod
    def uint16_to_registers(value):
        """ Convert a 16-bit unsigned integer (uint16) to one 16-bit integer """
        return [value]  # Already a 16-bit integer, directly useable as a Modbus register

    @staticmethod
    def uint32_to_registers(value):
        """ Convert a 32-bit unsigned integer (uint32) to two 16-bit integers """
        packed = struct.pack('<I', value)
        return list(struct.unpack('<HH', packed))

    @staticmethod
    def bool_to_registers(value):
        """ Convert a boolean value to one 16-bit integer """
        return [int(value)]

    @staticmethod
    def str_to_registers(value):
        """ Convert a string value to multiple 16-bit integers """
        return [ord(char) for char in value]

    @staticmethod
    def float32_from_registers(registers):
        """ Convert two 16-bit integers to a 32-bit float (float32) """
        value = struct.unpack('<f', struct.pack('<HH', *registers))[0]
        return value

    @staticmethod
    def float64_from_registers(registers):
        """ Convert four 16-bit integers to a 64-bit float (float64) """
        value = struct.unpack('<d', struct.pack('<HHHH', *registers))[0]
        return value

    @staticmethod
    def int16_from_registers(register):
        """ Convert one 16-bit integer to a 16-bit signed integer (int16) """
        return struct.unpack('<h', struct.pack('<H', register))[0]

    @staticmethod
    def int32_from_registers(registers):
        """ Convert two 16-bit integers to a 32-bit signed integer (int32) """
        value = struct.unpack('<i', struct.pack('<HH', *registers))[0]
        return value

    @staticmethod
    def uint16_from_registers(register):
        """ Convert one 16-bit integer to a 16-bit unsigned integer (uint16) """
        return register[0]

    @staticmethod
    def uint32_from_registers(registers):
        """ Convert two 16-bit integers to a 32-bit unsigned integer (uint32) """
        value = struct.unpack('<I', struct.pack('<HH', *registers))[0]
        return value

    @staticmethod
    def bool_from_registers(registers):
        """ Convert one 16-bit integer to a boolean value """
        return bool(registers[0])

    @staticmethod
    def str_from_registers(registers):
        """ Convert multiple 16-bit integers to a string value """
        return ''.join([chr(code) for code in registers])

    @classmethod
    def convert_from_registers(cls, registers, type):
        if type == 'float32':
            return cls.float32_from_registers(registers)
        elif type == 'float64' or type is float:
            return cls.float64_from_registers(registers)
        elif type == 'int16':
            return cls.int16_from_registers(registers[0])
        elif type == 'int32' or type is int:
            return cls.int32_from_registers(registers)
        elif type == 'uint16':
            return registers[0]
        elif type == 'uint32':
            return cls.uint32_from_registers(registers)
        elif type == 'bool' or type is bool:
            return cls.bool_from_registers(registers)
        elif type == 'str' or type is str:
            return cls.str_from_registers(registers)
        else:
            logger.error(f"Unrecognized type {type}, exiting...")
            raise ValueError(f"Unsupported data type: {type}")

    @classmethod
    def convert_to_registers(cls, value, type):
        if type == 'float32':
            return cls.float32_to_registers(value)
        elif type == 'float64' or type is float:
            return cls.float64_to_registers(value)
        elif type == 'int16':
            return cls.int16_to_registers(value)
        elif type == 'int32' or type is int:
            return cls.int32_to_registers(value)
        elif type == 'uint16':
            return cls.uint16_to_registers(value)
        elif type == 'uint32':
            return cls.uint32_to_registers(value)
        elif type == 'bool' or type is bool:
            return cls.bool_to_registers(value)
        elif type == 'str' or type is str:
            return cls.str_to_registers(value)
        else:
            logger.error(f"Unrecognized type {type}, exiting...")
            raise ValueError(f"Unsupported data type: {type}")