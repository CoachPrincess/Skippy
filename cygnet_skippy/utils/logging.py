# Notset = 0: This is the initial default setting of a log when it is created. It is not really relevant and most developers will not even take notice of this category. In many circles, it has already become nonessential. The root log is usually created with level WARNING.
# Debug = 10: This level gives detailed information, useful only when a problem is being diagnosed.
# Info = 20: This is used to confirm that everything is working as it should.
# Warning = 30: This level indicates that something unexpected has happened or some problem is about to happen in the near future.
# Error = 40: As it implies, an error has occurred. The software was unable to perform some function.
# Critical = 50: A serious error has occurred. The program itself may shut down or not be able to continue running properly.
import logging
from pathlib import Path

def setup_logger(
    name: str,
    log_file: Path,
    level: int = 10,
    logging_format: str = "%(asctime)s %(levelname)s %(message)s",
) -> logging.Logger:
    """
    Generates a logger and specifies the formatting.
    """
    formatter = logging.Formatter(logging_format)
    handler = logging.FileHandler(log_file)
    handler.setFormatter(formatter)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.addHandler(handler)

    return logger


def find_valid_logger(logger_id: str) -> logging.Logger:
    """
    In a running session searches for a specified logger.
    If none found generates a new failover logger.
    """
    fail_name = f"Fail_Over - {logger_id}"
    desired_loggers = [logger_id, fail_name]
    active_loggers = list(logging.Logger.manager.loggerDict.keys())
    check_result = [x for x in desired_loggers if x in active_loggers]

    if len(check_result) == 0:
        # if none of the loggers exist
        fail_log_path = Path(rf"logs\{fail_name}.log")
        fail_log_path.mkdir(parents=True, exist_ok=True)
        logger = setup_logger(fail_name, fail_log_path)
    else:
        # if they do exist get the first one
        logger = logging.getLogger(check_result[0])

    return logger
