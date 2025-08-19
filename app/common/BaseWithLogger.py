import logging

logging.basicConfig(
    format='%(asctime)s.%(msecs)03d %(levelname)s %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    level=logging.INFO
)

class BaseWithLogger:
    def __init__(self, logger_name):
        self.logger = logging.getLogger(logger_name)