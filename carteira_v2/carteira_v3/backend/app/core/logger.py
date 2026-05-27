"""
Sistema de logging profissional
"""
import logging
import logging.handlers
from datetime import datetime
import os

def setup_logger(name='carteira_escolar', log_file='logs/app.log'):
    """Configura logger com rotação de ficheiros"""
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # Handler para ficheiro
    file_handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=10_485_760, backupCount=5
    )
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s - %(message)s'
    ))
    logger.addHandler(file_handler)
    
    # Handler para console (apenas debug)
    if os.getenv('FLASK_DEBUG', 'False').lower() == 'true':
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))
        logger.addHandler(console_handler)
    
    return logger

def get_logger():
    return setup_logger()
