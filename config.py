import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Serial configuration
    SERIAL_PORT = os.getenv('SERIAL_PORT', '/dev/ttyUSB0')  # Default for Linux
    SERIAL_BAUDRATE = int(os.getenv('SERIAL_BAUDRATE', 115200))
    SERIAL_TIMEOUT = float(os.getenv('SERIAL_TIMEOUT', 1.0))
    
    # Flask configuration
    FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
    FLASK_PORT = int(os.getenv('FLASK_PORT', 5000))
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # Data configuration
    DATA_BUFFER_SIZE = int(os.getenv('DATA_BUFFER_SIZE', 100))
    UPDATE_INTERVAL = float(os.getenv('UPDATE_INTERVAL', 1.0))  # seconds