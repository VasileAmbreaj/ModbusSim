import logging


class ColorFormatter(logging.Formatter):
    def __init__(self, fmt=None, datefmt=None, style='%', validate=True, *,
                 defaults=None):
        reset = "\x1b[0m"

        self.FORMATS = {
        logging.DEBUG: "\x1b[0;34m" + fmt + reset,
        logging.INFO: "\x1b[0;37m" + fmt + reset,
        logging.WARNING: "\x1b[1;33m" + fmt + reset,
        logging.ERROR: "\x1b[4;31m" + fmt + reset,
        logging.CRITICAL: "\x1b[41m" + fmt + reset
        }

        super().__init__(fmt, datefmt, style, validate, defaults=defaults)

    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)


def config_logger(*, file_path: str=None, logger_name: str=None, enable_debug: bool=False, enable_colors=False):
    logger = logging.getLogger(logger_name)

    format_str = '%(asctime)s - %(filename)s:%(lineno)d - %(levelname)s - %(message)s'

    if enable_colors:
        formatter = ColorFormatter(fmt=format_str)
    else:
        formatter = logging.Formatter(fmt=format_str)

    if enable_debug:
        logger.setLevel(logging.DEBUG)
    else:
        logger.setLevel(logging.INFO)


    if file_path is not None:
        file_handler = logging.FileHandler(file_path, mode='a')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    else:
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    return logger

#
# logger = config_logger(enable_colors=True, enable_debug=True)
#
# logger.info("test")
# logger.debug("test")
# logger.warning("test")
# logger.error("test")
# logger.critical("test")