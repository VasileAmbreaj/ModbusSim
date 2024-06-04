from dataclasses import dataclass
from enum import Enum
from typing import Union


class ModbusException(Enum):
    ILLEGAL_FUNCTION = 0x01
    ILLEGAL_DATA_ADDRESS = 0x02
    ILLEGAL_DATA_VALUE = 0x03
    SLAVE_DEVICE_FAILURE = 0x04
    ACKNOWLEDGE = 0x05
    BUSY_SLAVE = 0x06
    NEGATIVE_ACKNOWLEDGE = 0x07
    MEMORY_PARITY_ERROR = 0x08
    UNAVAILABLE_GATEWAY_PATH = 0x0A
    RESPONSE_FAILURE_FROM_GATEWAY_TARGET_DEVICE = 0x0B


@dataclass
class ModbusRegisters(object):
    registers: list[int]
    exception: ModbusException


@dataclass
class ModbusResponse(object):
    transaction_id: int
    protocol_id: int
    length: int
    unit_id: int
    function_code: int
    byte_count: int
    registers: Union[list[int] | ModbusException]

