import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Serial configuration
    SERIAL_PORT = os.getenv('SERIAL_PORT', 'auto')  # 'auto' for auto-detection
    SERIAL_BAUDRATE = int(os.getenv('SERIAL_BAUDRATE', 115200))
    SERIAL_TIMEOUT = float(os.getenv('SERIAL_TIMEOUT', 1.0))
    
    # NodeMCU detection settings
    AUTO_DETECT_NODEMCU = os.getenv('AUTO_DETECT_NODEMCU', 'true').lower() == 'true'
    NODEMCU_DETECTION_CONFIDENCE = float(os.getenv('NODEMCU_DETECTION_CONFIDENCE', 0.5))
    TEST_COMMUNICATION = os.getenv('TEST_COMMUNICATION', 'true').lower() == 'true'
    
    # Flask configuration
    FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
    FLASK_PORT = int(os.getenv('FLASK_PORT', 5000))
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # Data configuration
    DATA_BUFFER_SIZE = int(os.getenv('DATA_BUFFER_SIZE', 100))
    UPDATE_INTERVAL = float(os.getenv('UPDATE_INTERVAL', 1.0))  # seconds
    
    # Logging configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO').upper()
    LOG_FILE = os.getenv('LOG_FILE', 'logs/bms_api.log')
    ENABLE_FILE_LOGGING = os.getenv('ENABLE_FILE_LOGGING', 'true').lower() == 'true'