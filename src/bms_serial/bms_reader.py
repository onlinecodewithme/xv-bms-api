import serial
import json
import logging
import threading
import time
import os
from datetime import datetime
from typing import Optional, Dict, Any
from ..utils.device_detector import NodeMCUDetector

# Configure logging
logger = logging.getLogger(__name__)

class BMSSerialReader:
    def __init__(self, config=None):
        # Import here to avoid circular imports
        if config is None:
            from config.settings import Config
            config = Config
            
        self.config = config
        self.serial_connection: Optional[serial.Serial] = None
        self.latest_data: Dict[str, Any] = {}
        self.is_running = False
        self.read_thread: Optional[threading.Thread] = None
        self.data_lock = threading.Lock()
        self.device_detector = NodeMCUDetector()
        self.current_port = None
        self.data_buffer = ""  # Buffer for accumulating partial data
        
    def auto_detect_port(self) -> Optional[str]:
        """
        Automatically detect the NodeMCU port
        Returns the detected port or None if no suitable port found
        """
        logger.info("Starting NodeMCU auto-detection...")
        
        if self.config.SERIAL_PORT != 'auto':
            # Manual port specified
            logger.info(f"Using manually configured port: {self.config.SERIAL_PORT}")
            return self.config.SERIAL_PORT
        
        if not self.config.AUTO_DETECT_NODEMCU:
            logger.error("Auto-detection is disabled but no manual port specified")
            return None
        
        # Auto-detect NodeMCU
        result = self.device_detector.auto_detect_nodemcu(
            test_communication=self.config.TEST_COMMUNICATION
        )
        
        if result:
            detected_port = result['device']
            logger.info(f"Auto-detected NodeMCU at: {detected_port}")
            logger.info(f"Device details: {result['description']}")
            logger.info(f"Detection confidence: {result['confidence_score']:.2f}")
            return detected_port
        else:
            logger.error("NodeMCU auto-detection failed")
            return None
    
    def connect(self, port_override: Optional[str] = None) -> bool:
        """
        Connect to the serial port
        Returns True if successful, False otherwise
        """
        try:
            # Determine which port to use
            port_to_use = port_override or self.auto_detect_port()
            
            if not port_to_use:
                logger.error("No serial port available for connection")
                return False
            
            # Close existing connection if any
            if self.serial_connection and self.serial_connection.is_open:
                self.disconnect()
            
            self.serial_connection = serial.Serial(
                port=port_to_use,
                baudrate=self.config.SERIAL_BAUDRATE,
                timeout=self.config.SERIAL_TIMEOUT
            )
            
            # Wait for connection to stabilize
            time.sleep(2)
            
            self.current_port = port_to_use
            logger.info(f"Connected to {port_to_use} at {self.config.SERIAL_BAUDRATE} baud")
            return True
            
        except serial.SerialException as e:
            logger.error(f"Failed to connect to serial port: {e}")
            self.serial_connection = None
            self.current_port = None
            return False
        except Exception as e:
            logger.error(f"Unexpected error during serial connection: {e}")
            self.serial_connection = None
            self.current_port = None
            return False
    
    def disconnect(self):
        """Close the serial connection"""
        if self.serial_connection and self.serial_connection.is_open:
            self.serial_connection.close()
            logger.info(f"Serial connection closed: {self.current_port}")
        self.serial_connection = None
        self.current_port = None
    
    def parse_bms_data(self, raw_data: str) -> Optional[Dict[str, Any]]:
        """
        Parse BMS data from the raw serial input
        Expected formats:
        1. BMS_DATA:{json} - ESP32 Daly BMS integration format
        2. JSON string - Simple JSON format
        3. CSV - comma-separated values
        """
        try:
            # Remove any whitespace and newlines
            clean_data = raw_data.strip()
            
            if not clean_data:
                return None
            
            # Check for BMS_DATA: prefix (ESP32 Daly BMS format)
            if clean_data.startswith('BMS_DATA:'):
                json_data = clean_data[9:]  # Remove 'BMS_DATA:' prefix
                try:
                    data = json.loads(json_data)
                    if isinstance(data, dict):
                        # Parse the comprehensive BMS data
                        return self._parse_daly_bms_data(data)
                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to parse BMS_DATA JSON: {e}")
                    return None
            
            # Skip debug/status lines from ESP32
            debug_keywords = [
                'Reading BMS data',
                'Notification received:',
                'Connecting to BMS',
                'BLE connection',
                'ESP32',
                'Starting'
            ]
            
            if any(keyword in clean_data for keyword in debug_keywords):
                return None  # Skip debug lines
            
            # Try to parse as simple JSON
            try:
                data = json.loads(clean_data)
                if isinstance(data, dict):
                    # Add timestamp and source info for simple JSON
                    data['timestamp'] = datetime.now().isoformat()
                    data['source_port'] = self.current_port
                    data['format'] = 'simple_json'
                    return data
            except json.JSONDecodeError:
                pass
            
            # Try CSV format: voltage,current,temperature,soc,status
            parts = clean_data.split(',')
            if len(parts) >= 4:
                try:
                    parsed_data = {
                        'voltage': float(parts[0]),
                        'current': float(parts[1]),
                        'temperature': float(parts[2]),
                        'soc': float(parts[3]),
                        'status': parts[4].strip() if len(parts) > 4 else 'unknown',
                        'timestamp': datetime.now().isoformat(),
                        'source_port': self.current_port,
                        'format': 'csv'
                    }
                    return parsed_data
                except (ValueError, IndexError) as e:
                    logger.warning(f"Failed to parse CSV data: {e}")
            
            # If parsing fails, return raw data with timestamp
            return {
                'raw_data': clean_data,
                'timestamp': datetime.now().isoformat(),
                'source_port': self.current_port,
                'parse_error': 'Unable to parse data format',
                'format': 'raw'
            }
            
        except Exception as e:
            logger.error(f"Error parsing BMS data: {e}")
            return None
    
    def _parse_daly_bms_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse comprehensive Daly BMS data from ESP32 integration
        """
        try:
            # Extract basic device info
            result = {
                'timestamp': datetime.now().isoformat(),
                'source_port': self.current_port,
                'format': 'daly_bms',
                'device_info': {
                    'device': data.get('device', 'Unknown'),
                    'mac_address': data.get('mac_address', 'Unknown'),
                    'esp32_timestamp': data.get('timestamp'),
                    'data_found': data.get('data_found', False)
                }
            }
            
            # Extract parsed BMS data if available
            daly_protocol = data.get('daly_protocol', {})
            commands = daly_protocol.get('commands', {})
            main_info = commands.get('main_info', {})
            parsed_data = main_info.get('parsed_data', {})
            
            if parsed_data:
                # Cell voltages (16 cells)
                cell_voltages = parsed_data.get('cellVoltages', [])
                result['cell_voltages'] = [
                    {
                        'cell_number': cell.get('cellNumber'),
                        'voltage': cell.get('voltage')
                    }
                    for cell in cell_voltages
                ]
                
                # Pack data
                result['pack_voltage'] = parsed_data.get('packVoltage')
                result['current'] = parsed_data.get('current')
                result['soc'] = parsed_data.get('soc')
                result['remaining_capacity'] = parsed_data.get('remainingCapacity')
                result['total_capacity'] = parsed_data.get('totalCapacity')
                result['cycles'] = parsed_data.get('cycles')
                
                # Temperatures
                temperatures = parsed_data.get('temperatures', [])
                result['temperatures'] = [
                    {
                        'sensor': temp.get('sensor'),
                        'temperature': temp.get('temperature')
                    }
                    for temp in temperatures
                ]
                
                # MOS Status
                mos_status = parsed_data.get('mosStatus', {})
                result['mos_status'] = {
                    'charging_mos': mos_status.get('chargingMos'),
                    'discharging_mos': mos_status.get('dischargingMos'),
                    'balancing': mos_status.get('balancing')
                }
                
                # Calculated fields
                if result['cell_voltages']:
                    voltages = [cell['voltage'] for cell in result['cell_voltages'] if cell['voltage']]
                    if voltages:
                        result['cell_stats'] = {
                            'max_voltage': max(voltages),
                            'min_voltage': min(voltages),
                            'average_voltage': sum(voltages) / len(voltages),
                            'voltage_diff': max(voltages) - min(voltages),
                            'cell_count': len(voltages)
                        }
                
                # Power calculation
                if result['pack_voltage'] and result['current']:
                    result['power'] = result['pack_voltage'] * result['current']
                
                # Protocol info (for debugging)
                result['protocol_info'] = {
                    'status': daly_protocol.get('status'),
                    'notifications': daly_protocol.get('notifications'),
                    'command_sent': main_info.get('command_sent'),
                    'response_received': main_info.get('response_received'),
                    'checksum': parsed_data.get('checksum'),
                    'bms_timestamp': parsed_data.get('timestamp')
                }
            
            # Include full raw data for debugging
            result['raw_data'] = data
            
            logger.debug(f"Parsed Daly BMS data: Pack={result.get('pack_voltage')}V, "
                        f"SOC={result.get('soc')}%, Cells={len(result.get('cell_voltages', []))}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error parsing Daly BMS data: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'source_port': self.current_port,
                'format': 'daly_bms_error',
                'parse_error': str(e),
                'raw_data': data
            }
    
    def read_data_continuously(self):
        """
        Continuously read data from serial port in a separate thread
        Uses the same proven logic as the working ROS2 implementation
        """
        logger.info("Starting continuous data reading...")
        consecutive_errors = 0
        max_consecutive_errors = 5
        message_count = 0
        
        while self.is_running:
            try:
                if self.serial_connection and self.serial_connection.is_open:
                    if self.serial_connection.in_waiting > 0:
                        # Read line from serial (same as ROS2 implementation)
                        line = self.serial_connection.readline().decode('utf-8', errors='ignore').strip()
                        
                        if line:
                            # DEBUG: Log what we received
                            parsed_data_prefix = '"parsed_data":'
                            ellipsis = '...' if len(line) > 100 else ''
                            logger.info(f"DEBUG - Raw line (len={len(line)}): starts_BMS={line.startswith('BMS_DATA:')}, starts_parsed={line.startswith(parsed_data_prefix)} | {line[:100]}{ellipsis}")
                        
                        if line.startswith('BMS_DATA:'):
                            # Complete BMS_DATA message
                            json_data = line[9:]  # Remove 'BMS_DATA:' prefix
                            logger.info(f"DEBUG - BMS_DATA json (len={len(json_data)}): {json_data[:100]}{'...' if len(json_data) > 100 else ''}")
                            logger.info(f"DEBUG - JSON around char 237: ...{json_data[230:245]}...")
                            self.process_bms_data(json_data)
                            
                        elif line.startswith(parsed_data_prefix):
                            # Handle partial JSON data that starts with parsed_data (same as ROS2)
                            logger.info(f"DEBUG - Partial parsed_data message detected: {line[:50]}...")
                            reconstructed_json = self.reconstruct_json_from_partial(line)
                            if reconstructed_json:
                                self.process_bms_data(reconstructed_json)
                                
                        elif line:
                            # Log other ESP32 messages for debugging
                            logger.debug(f"ESP32: {line}")
                        
                        consecutive_errors = 0  # Reset error counter
                    
                else:
                    time.sleep(0.01)  # Small delay when no data
                    
            except serial.SerialException as e:
                logger.error(f"Serial communication error: {e}")
                consecutive_errors += 1
                if consecutive_errors >= max_consecutive_errors:
                    logger.error("Too many serial errors, attempting reconnect...")
                    if self.connect():
                        consecutive_errors = 0
                    else:
                        time.sleep(5)
                else:
                    time.sleep(1)
            except Exception as e:
                logger.error(f"Unexpected error in read loop: {e}")
                time.sleep(1)
    
    def reconstruct_json_from_partial(self, partial_line: str) -> Optional[str]:
        """
        Reconstruct full JSON from partial data that starts with parsed_data
        Same logic as the working ROS2 implementation
        """
        try:
            logger.debug(f"Attempting to reconstruct JSON from {len(partial_line)} chars")
            
            if partial_line.startswith('"parsed_data":'):
                # Remove the "parsed_data": prefix
                data_part = partial_line[15:]  # Remove '"parsed_data":'
                
                # Find the end of the parsed_data object by counting braces properly
                brace_count = 0
                end_index = -1
                in_string = False
                escape_next = False
                started = False
                
                for i, char in enumerate(data_part):
                    if escape_next:
                        escape_next = False
                        continue
                    
                    if char == '\\':
                        escape_next = True
                        continue
                    
                    if char == '"' and not escape_next:
                        in_string = not in_string
                        continue
                    
                    if not in_string:
                        if char == '{':
                            brace_count += 1
                            started = True
                        elif char == '}' and started:
                            brace_count -= 1
                            if brace_count == 0:
                                end_index = i + 1
                                break
                
                if end_index > 0:
                    parsed_data_json = data_part[:end_index]
                    logger.debug(f"Extracted parsed_data JSON: {len(parsed_data_json)} chars")
                    
                    # Try to parse just the parsed_data part
                    try:
                        parsed_data_obj = json.loads(parsed_data_json)
                        logger.debug(f"Successfully parsed JSON object with {len(parsed_data_obj)} keys")
                    except json.JSONDecodeError as e:
                        logger.debug(f"Failed to parse parsed_data JSON: {e}")
                        return None
                    
                    # Create a minimal valid JSON structure (same as ROS2)
                    reconstructed = {
                        "timestamp": int(time.time() * 1000),
                        "device": "DL-41181201189F",
                        "mac_address": "41:18:12:01:18:9f",
                        "daly_protocol": {
                            "status": "characteristics_found",
                            "commands": {
                                "main_info": {
                                    "parsed_data": parsed_data_obj
                                }
                            }
                        },
                        "data_found": True
                    }
                    
                    logger.debug("Reconstructed complete JSON structure")
                    return json.dumps(reconstructed)
                else:
                    logger.debug("Could not find end of parsed_data object")
                    
        except Exception as e:
            logger.debug(f"Failed to reconstruct JSON: {e}")
            
        return None
    
    def process_bms_data(self, json_data: str):
        """
        Process BMS data from ESP32
        Same logic as the working ROS2 implementation
        """
        try:
            data = json.loads(json_data)
            
            if not data.get('data_found', False):
                logger.debug("No BMS data found in message")
                return
            
            # Extract parsed data from the nested structure (same as ROS2)
            daly_protocol = data.get('daly_protocol', {})
            commands = daly_protocol.get('commands', {})
            main_info = commands.get('main_info', {})
            parsed_data = main_info.get('parsed_data', {})
            
            # Handle case where parsed_data is directly in daly_protocol (reconstructed JSON)
            if not parsed_data:
                parsed_data = daly_protocol.get('parsed_data', {})
            
            if not parsed_data:
                logger.warning("No parsed data in BMS message")
                return
            
            # Parse the comprehensive BMS data
            bms_data = self._parse_daly_bms_data_from_parsed(data, parsed_data)
            
            if bms_data:
                with self.data_lock:
                    self.latest_data = bms_data
                
                # Log success periodically
                soc = bms_data.get('soc', 0)
                voltage = bms_data.get('pack_voltage', 0)
                current = bms_data.get('current', 0)
                logger.info(f"BMS: {voltage:.2f}V, {current:.2f}A, {soc:.1f}% SOC")
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
        except Exception as e:
            logger.error(f"BMS data processing error: {e}")
    
    def _parse_daly_bms_data_from_parsed(self, original_data: Dict[str, Any], parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse comprehensive Daly BMS data from parsed_data section
        Same extraction logic as ROS2 implementation
        """
        try:
            # Extract basic device info
            result = {
                'timestamp': datetime.now().isoformat(),
                'source_port': self.current_port,
                'format': 'daly_bms',
                'device_info': {
                    'device': original_data.get('device', 'DL-41181201189F'),
                    'mac_address': original_data.get('mac_address', '41:18:12:01:18:9f'),
                    'esp32_timestamp': original_data.get('timestamp'),
                    'data_found': original_data.get('data_found', False)
                }
            }
            
            # Cell voltages (16 cells)
            cell_voltages_data = parsed_data.get('cellVoltages', [])
            result['cell_voltages'] = [
                {
                    'cell_number': cell.get('cellNumber'),
                    'voltage': cell.get('voltage')
                }
                for cell in cell_voltages_data
            ]
            
            # Pack data
            result['pack_voltage'] = parsed_data.get('packVoltage')
            result['current'] = parsed_data.get('current')
            result['soc'] = parsed_data.get('soc')
            result['remaining_capacity'] = parsed_data.get('remainingCapacity')
            result['total_capacity'] = parsed_data.get('totalCapacity')
            result['cycles'] = parsed_data.get('cycles')
            
            # Temperatures
            temperatures = parsed_data.get('temperatures', [])
            result['temperatures'] = [
                {
                    'sensor': temp.get('sensor'),
                    'temperature': temp.get('temperature')
                }
                for temp in temperatures
            ]
            
            # MOS Status
            mos_status = parsed_data.get('mosStatus', {})
            result['mos_status'] = {
                'charging_mos': mos_status.get('chargingMos'),
                'discharging_mos': mos_status.get('dischargingMos'),
                'balancing': mos_status.get('balancing')
            }
            
            # Calculated fields
            if result['cell_voltages']:
                voltages = [cell['voltage'] for cell in result['cell_voltages'] if cell['voltage']]
                if voltages:
                    result['cell_stats'] = {
                        'max_voltage': max(voltages),
                        'min_voltage': min(voltages),
                        'average_voltage': sum(voltages) / len(voltages),
                        'voltage_diff': max(voltages) - min(voltages),
                        'cell_count': len(voltages)
                    }
            
            # Power calculation
            if result['pack_voltage'] and result['current']:
                result['power'] = result['pack_voltage'] * result['current']
            
            # Protocol info (for debugging)
            result['protocol_info'] = {
                'checksum': parsed_data.get('checksum'),
                'bms_timestamp': parsed_data.get('timestamp')
            }
            
            # Include full raw data for debugging
            result['raw_data'] = original_data
            
            logger.debug(f"Parsed Daly BMS data: Pack={result.get('pack_voltage')}V, "
                        f"SOC={result.get('soc')}%, Cells={len(result.get('cell_voltages', []))}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error parsing Daly BMS data from parsed section: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'source_port': self.current_port,
                'format': 'daly_bms_error',
                'parse_error': str(e),
                'raw_data': original_data
            }
    
    def start_reading(self, port_override: Optional[str] = None) -> bool:
        """
        Start reading data in a background thread
        Returns True if successful, False otherwise
        """
        if self.is_running:
            logger.warning("Data reading is already running")
            return True
        
        if not self.serial_connection or not self.serial_connection.is_open:
            if not self.connect(port_override):
                return False
        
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
                    'timestamp': datetime.now().isoformat(),
                    'source_port': self.current_port
                }
            return self.latest_data.copy()
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get the current connection status"""
        is_connected = (self.serial_connection and 
                       self.serial_connection.is_open and 
                       self.is_running)
        
        return {
            'connected': is_connected,
            'port': self.current_port or 'None',
            'configured_port': self.config.SERIAL_PORT,
            'baudrate': self.config.SERIAL_BAUDRATE,
            'reading': self.is_running,
            'auto_detection_enabled': self.config.AUTO_DETECT_NODEMCU,
            'timestamp': datetime.now().isoformat()
        }
    
    def get_available_ports(self) -> Dict[str, Any]:
        """Get information about available serial ports"""
        try:
            ports_info = self.device_detector.scan_ports()
            summary = self.device_detector.get_port_summary()
            
            return {
                'available_ports': ports_info,
                'summary': summary,
                'nodemcu_candidates': [
                    port for port in ports_info 
                    if port['confidence_score'] >= self.config.NODEMCU_DETECTION_CONFIDENCE
                ],
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Error scanning ports: {e}")
            return {
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def reconnect(self) -> bool:
        """
        Disconnect and reconnect to the serial port
        """
        logger.info("Reconnecting to serial port...")
        
        # Stop current reading
        was_reading = self.is_running
        if was_reading:
            self.stop_reading()
        
        # Wait a moment
        time.sleep(1)
        
        # Reconnect
        success = self.connect()
        
        # Restart reading if it was running before
        if success and was_reading:
            self.start_reading()
        
        return success