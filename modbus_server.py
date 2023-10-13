import asyncio
import logging

from pymodbus.framer import ModbusSocketFramer
from pymodbus.server import StartAsyncTcpServer
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext, ModbusSparseDataBlock

logging.basicConfig()
_logger = logging.getLogger(__file__)
_logger.setLevel(logging.INFO)


async def create_modbus_server(start_address=None, values=None, slave_ids=None, is_autoincrement=False):
    # Create data blocks for each table (we'll use Holding Registers in this example)

    _logger.info("### Create datastore")
    if start_address is not None:
        if values:
            values.extend([0x00] * (65536 - len(values)))
            _logger.info("### Using function values and address")
            block = ModbusSequentialDataBlock(start_address, values=values)
        else:
            _logger.info("### Using function address")
            block = ModbusSequentialDataBlock(start_address, values=[0x01] * 65536)
    else:
        _logger.info("### Using default params")
        block = ModbusSequentialDataBlock.create()

    print(block)
    _logger.info("### Create slave definitions")

    if slave_ids:
        # Create a slave context
        _store_dict = {}
        for slave_id in slave_ids:
            store = ModbusSlaveContext(hr=block, zero_mode=True)
            _store_dict[hex(slave_id)] = store

        context = ModbusServerContext(slaves=_store_dict, single=False)

    else:
        # Create a slave context
        store = ModbusSlaveContext(hr=block, zero_mode=True)

        # Create a server context
        context = ModbusServerContext(slaves=store, single=True)

    txt = f"### start ASYNC server, listening on {502} - {'localhost'}"
    _logger.info(txt)
    # Start the server
    server = await StartAsyncTcpServer(context=context,
                                       address=("localhost", 502),
                                       framer=ModbusSocketFramer)

    return server


    # # If auto-increment is enabled, start a loop to increment values
    # if is_autoincrement:
    #     def update_values():
    #         for address in data:
    #             data[address] += 1
    #             block.setValues(0, address, [data[address]])
    #
    #     loop = LoopingCall(f=update_values)
    #     loop.start(1.0)  # Run every second
    #
    # return server


def stop_all_servers(server):
    server.server_close()  # This is the correct method to close the server

asyncio.run(create_modbus_server(0)) # , [1,2,3,4,5,6,7,8,9,10]
