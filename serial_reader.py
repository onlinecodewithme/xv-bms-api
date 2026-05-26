import serial
import json
import logging
import threading
import time
from datetime import datetime
from typing import Optional, Dict, Any
from config import Config

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BMSSerialReader:
    def __init__(self):
        self.serial_connection: Optional[serial.Serial] = None
        self.latest_data: Dict[str, Any] = {}
        self.is_running = False
        self.read_thread: Optional[threading.Thread] = None
        self.data_lock = threading.Lock()
        
    def connect(self) -> bool:
        """
        Connect to the serial port
        Returns True if successful, False otherwise
        """
        try:
            self.serial_connection = serial.Serial(
                port=Config.SERIAL_PORT,
                baudrate=Config.SERIAL_BAUDRATE,
                timeout=Config.SERIAL_TIMEOUT
            )
            
            # Wait for connection to stabilize
            time.sleep(2)
            
            logger.info(f"Connected to {Config.SERIAL_PORT} at {Config.SERIAL_BAUDRATE} baud")
            return True
            
        except serial.SerialException as e:
            logger.error(f"Failed to connect to serial port: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during serial connection: {e}")
            return False
    
    def disconnect(self):
        """Close the serial connection"""
        if self.serial_connection and self.serial_connection.is_open:
            self.serial_connection.close()
            logger.info("Serial connection closed")
    
    def parse_bms_data(self, raw_data: str) -> Optional[Dict[str, Any]]:
        """
        Parse BMS data from the raw serial input
        Expected format: JSON string or comma-separated values
        """
        try:
            # Remove any whitespace and newlines
            clean_data = raw_data.strip()
            
            if not clean_data:
                return None
            
            # Try to parse as JSON first
            try:
                data = json.loads(clean_data)
                if isinstance(data, dict):
                    # Add timestamp
                    data['timestamp'] = datetime.now().isoformat()
                    return data
            except json.JSONDecodeError:
                pass
            
            # If not JSON, try to parse as comma-separated values
            # Expected format: voltage,current,temperature,soc,status
            parts = clean_data.split(',')
            if len(parts) >= 4:
                try:
                    parsed_data = {
                        'voltage': float(parts[0]),
                        'current': float(parts[1]),
                        'temperature': float(parts[2]),
                        'soc': float(parts[3]),  # State of Charge
                        'status': parts[4] if len(parts) > 4 else 'unknown',
                        'timestamp': datetime.now().isoformat()
                    }
                    return parsed_data
                except (ValueError, IndexError) as e:
                    logger.warning(f"Failed to parse CSV data: {e}")
                    
            # If parsing fails, return raw data with timestamp
            return {
                'raw_data': clean_data,
                'timestamp': datetime.now().isoformat(),
                'parse_error': 'Unable to parse data format'
            }
            
        except Exception as e:
            logger.error(f"Error parsing BMS data: {e}")
            return None
    
    def read_data_continuously(self):
        """
        Continuously read data from serial port in a separate thread
        """
        logger.info("Starting continuous data reading...")
        
        while self.is_running:
            try:
                if self.serial_connection and self.serial_connection.is_open:
                    if self.serial_connection.in_waiting > 0:
                        # Read line from serial
                        raw_line = self.serial_connection.readline().decode('utf-8', errors='ignore')
                        
                        if raw_line:
                            parsed_data = self.parse_bms_data(raw_line)
                            
                            if parsed_data:
                                with self.data_lock:
                                    self.latest_data = parsed_data
                                logger.debug(f"Updated BMS data: {parsed_data}")
                    
                    # Small delay to prevent excessive CPU usage
                    time.sleep(0.1)
                else:
                    logger.warning("Serial connection not available")
                    time.sleep(1)
                    
            except serial.SerialException as e:
                logger.error(f"Serial communication error: {e}")
                time.sleep(1)
            except Exception as e:
                logger.error(f"Unexpected error in read loop: {e}")
                time.sleep(1)
    
    def start_reading(self) -> bool:
        """
        Start reading data in a background thread
        Returns True if successful, False otherwise
        """
        if not self.serial_connection or not self.serial_connection.is_open:
            if not self.connect():
                return False
        
        if self.is_running:
            logger.warning("Data reading is already running")
            return True
        
        self.is_running = True
        self.read_thread = threading.Thread(target=self.read_data_continuously, daemon=True)
        self.read_thread.start()
        
        logger.info("Started background data reading thread")
        return True
    
    def stop_reading(self):
        """Stop the background reading thread"""
        self.is_running = False
        
        if self.read_thread and self.read_thread.is_alive():
            self.read_thread.join(timeout=2)
        
        self.disconnect()
        logger.info("Stopped background data reading")
    
    def get_latest_data(self) -> Dict[str, Any]:
        """
        Get the latest BMS data
        Returns the most recent data or empty dict if no data available
        """
        with self.data_lock:
            if not self.latest_data:
                return {
                    'status': 'no_data',
                    'message': 'No BMS data received yet',
                    'timestamp': datetime.now().isoformat()
                }
            return self.latest_data.copy()
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get the current connection status"""
        is_connected = (self.serial_connection and 
                       self.serial_connection.is_open and 
                       self.is_running)
        
        return {
            'connected': is_connected,
            'port': Config.SERIAL_PORT,
            'baudrate': Config.SERIAL_BAUDRATE,
            'reading': self.is_running,
            'timestamp': datetime.now().isoformat()
        }