#!/usr/bin/env python3
"""
Simple BMS Serial Reader - Direct port of working ROS2 implementation
Clean and straightforward approach without complex parsing logic
"""

import serial
import json
import threading
import time
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS

class SimpleBMSReader:
    def __init__(self, port='/dev/ttyUSB0', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.latest_data = {}
        self.running = False
        self.thread = None
        self.data_lock = threading.Lock()
        
    def connect(self):
        """Connect to serial port"""
        try:
            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(2)  # Let connection stabilize
            print(f"Connected to {self.port} at {self.baudrate} baud")
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from serial port"""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            print("Serial connection closed")
    
    def read_loop(self):
        """Main reading loop - exact same logic as working ROS2"""
        print("Starting data reading loop...")
        
        while self.running:
            try:
                if self.serial_conn and self.serial_conn.is_open:
                    # Read line by line (same as ROS2)
                    line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
                    
                    if line:
                        # Handle BMS_DATA messages
                        if line.startswith('BMS_DATA:'):
                            json_str = line[9:]  # Remove 'BMS_DATA:' prefix
                            self.process_complete_message(json_str)
                            
                        # Handle partial messages starting with "parsed_data":
                        elif line.startswith('"parsed_data":'):
                            self.process_partial_message(line)
                            
                        # Log other messages
                        else:
                            if len(line) > 20:  # Only log meaningful messages
                                print(f"ESP32: {line[:100]}...")
                                
            except Exception as e:
                print(f"Read error: {e}")
                time.sleep(1)
                
        print("Data reading loop stopped")
    
    def process_complete_message(self, json_str):
        """Process complete BMS_DATA message"""
        try:
            # Try parsing as-is first
            data = json.loads(json_str)
            self.extract_bms_data(data)
            print(f"✅ Processed complete message: {len(json_str)} chars")
            
        except json.JSONDecodeError as e:
            print(f"❌ JSON parse error at char {e.pos}: {e}")
            
            # Try cleaning up the JSON (remove malformed parts)
            cleaned_json = self.cleanup_malformed_json(json_str, e.pos)
            if cleaned_json:
                try:
                    data = json.loads(cleaned_json)
                    self.extract_bms_data(data)
                    print(f"✅ Processed after cleanup: {len(cleaned_json)} chars")
                except:
                    print("❌ Cleanup failed, skipping message")
    
    def process_partial_message(self, partial_line):
        """Process partial message starting with parsed_data"""
        try:
            # Extract just the parsed_data JSON object
            data_part = partial_line[15:]  # Remove '"parsed_data":'
            
            # Find the complete JSON object boundaries
            brace_count = 0
            end_pos = -1
            in_string = False
            escape_next = False
            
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
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end_pos = i + 1
                            break
            
            if end_pos > 0:
                parsed_data_json = data_part[:end_pos]
                parsed_data = json.loads(parsed_data_json)
                
                # Create minimal structure (same as ROS2)
                complete_data = {
                    "timestamp": int(time.time() * 1000),
                    "device": "DL-41181201189F",
                    "mac_address": "41:18:12:01:18:9f",
                    "daly_protocol": {
                        "commands": {
                            "main_info": {
                                "parsed_data": parsed_data
                            }
                        }
                    },
                    "data_found": True
                }
                
                self.extract_bms_data(complete_data)
                print(f"✅ Processed partial message: {len(partial_line)} chars")
                
        except Exception as e:
            print(f"❌ Partial message error: {e}")
    
    def cleanup_malformed_json(self, json_str, error_pos):
        """Try to clean up malformed JSON around the error position"""
        try:
            # Look for common issues around the error position
            context_start = max(0, error_pos - 50)
            context_end = min(len(json_str), error_pos + 50)
            context = json_str[context_start:context_end]
            
            print(f"Malformed JSON context: ...{context}...")
            
            # Try common fixes
            fixes = [
                # Fix TRUE/FALSE (should be true/false)
                json_str.replace('TRUE', 'true').replace('FALSE', 'false'),
                
                # Fix missing quotes around values
                json_str.replace(':TRUE', ':true').replace(':FALSE', ':false'),
                
                # Remove trailing commas
                json_str.replace(',}', '}').replace(',]', ']'),
                
                # Fix double colons
                json_str.replace('::', ':'),
            ]
            
            for fixed_json in fixes:
                if fixed_json != json_str:
                    return fixed_json
                    
        except Exception:
            pass
            
        return None
    
    def extract_bms_data(self, data):
        """Extract BMS data from parsed JSON (same structure as ROS2)"""
        try:
            print(f"🔍 Debug - data keys: {list(data.keys())}")
            print(f"🔍 Debug - data_found: {data.get('data_found', 'MISSING')}")
            
            if not data.get('data_found', False):
                print("❌ No data_found=true, skipping")
                return
            
            # Navigate to parsed_data (same path as ROS2)
            daly_protocol = data.get('daly_protocol', {})
            print(f"🔍 Debug - daly_protocol keys: {list(daly_protocol.keys())}")
            
            commands = daly_protocol.get('commands', {})
            print(f"🔍 Debug - commands keys: {list(commands.keys())}")
            
            main_info = commands.get('main_info', {})
            print(f"🔍 Debug - main_info keys: {list(main_info.keys())}")
            
            parsed_data = main_info.get('parsed_data', {})
            print(f"🔍 Debug - parsed_data keys: {list(parsed_data.keys())}")
            
            if not parsed_data:
                print("❌ No parsed_data found, skipping")
                return
            
            # Extract all the BMS information
            bms_info = {
                'timestamp': datetime.now().isoformat(),
                'device': data.get('device', 'Unknown'),
                'mac_address': data.get('mac_address', 'Unknown'),
                
                # Cell voltages
                'cell_voltages': [
                    {'cell': cell.get('cellNumber'), 'voltage': cell.get('voltage')}
                    for cell in parsed_data.get('cellVoltages', [])
                ],
                
                # Pack data
                'pack_voltage': parsed_data.get('packVoltage'),
                'current': parsed_data.get('current'),
                'soc': parsed_data.get('soc'),
                'remaining_capacity': parsed_data.get('remainingCapacity'),
                'total_capacity': parsed_data.get('totalCapacity'),
                'cycles': parsed_data.get('cycles'),
                
                # Temperatures
                'temperatures': [
                    {'sensor': temp.get('sensor'), 'temperature': temp.get('temperature')}
                    for temp in parsed_data.get('temperatures', [])
                ],
                
                # MOS status
                'mos_status': {
                    'charging': parsed_data.get('mosStatus', {}).get('chargingMos'),
                    'discharging': parsed_data.get('mosStatus', {}).get('dischargingMos'),
                    'balancing': parsed_data.get('mosStatus', {}).get('balancing')
                }
            }
            
            # Calculate additional stats
            if bms_info['cell_voltages']:
                voltages = [cell['voltage'] for cell in bms_info['cell_voltages'] if cell['voltage']]
                if voltages:
                    bms_info['cell_stats'] = {
                        'max_voltage': max(voltages),
                        'min_voltage': min(voltages),
                        'average_voltage': sum(voltages) / len(voltages),
                        'voltage_diff': max(voltages) - min(voltages),
                        'cell_count': len(voltages)
                    }
            
            # Calculate power
            if bms_info['pack_voltage'] and bms_info['current']:
                bms_info['power'] = bms_info['pack_voltage'] * bms_info['current']
            
            # Store the latest data
            with self.data_lock:
                self.latest_data = bms_info
                
            # Log key metrics
            print(f"📊 BMS: {bms_info.get('pack_voltage', 0):.2f}V, "
                  f"{bms_info.get('current', 0):.2f}A, "
                  f"{bms_info.get('soc', 0):.1f}% SOC")
                  
        except Exception as e:
            print(f"❌ Extract error: {e}")
    
    def get_data(self):
        """Get latest BMS data"""
        with self.data_lock:
            return self.latest_data.copy() if self.latest_data else {}
    
    def start(self):
        """Start the reader"""
        if self.connect():
            self.running = True
            self.thread = threading.Thread(target=self.read_loop, daemon=True)
            self.thread.start()
            return True
        return False
    
    def stop(self):
        """Stop the reader"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        self.disconnect()

# Flask API
app = Flask(__name__)
CORS(app)

# Global BMS reader instance
bms = SimpleBMSReader()

@app.route('/')
def home():
    return jsonify({
        'message': 'Simple BMS API - Direct ROS2 Port',
        'version': '1.0.0',
        'status': 'running' if bms.running else 'stopped'
    })

@app.route('/bms/data')
def get_bms_data():
    """Get all BMS data"""
    return jsonify(bms.get_data())

@app.route('/bms/cells')
def get_cells():
    """Get cell voltages only"""
    data = bms.get_data()
    return jsonify({
        'cell_voltages': data.get('cell_voltages', []),
        'cell_stats': data.get('cell_stats', {}),
        'timestamp': data.get('timestamp')
    })

@app.route('/bms/pack')
def get_pack():
    """Get pack-level data"""
    data = bms.get_data()
    return jsonify({
        'pack_voltage': data.get('pack_voltage'),
        'current': data.get('current'),
        'power': data.get('power'),
        'soc': data.get('soc'),
        'remaining_capacity': data.get('remaining_capacity'),
        'total_capacity': data.get('total_capacity'),
        'cycles': data.get('cycles'),
        'timestamp': data.get('timestamp')
    })

@app.route('/bms/temperatures')
def get_temperatures():
    """Get temperature data"""
    data = bms.get_data()
    return jsonify({
        'temperatures': data.get('temperatures', []),
        'timestamp': data.get('timestamp')
    })

@app.route('/bms/mos')
def get_mos():
    """Get MOS status"""
    data = bms.get_data()
    return jsonify({
        'mos_status': data.get('mos_status', {}),
        'timestamp': data.get('timestamp')
    })

@app.route('/bms/status')
def get_status():
    """Get connection status"""
    return jsonify({
        'connected': bms.running,
        'port': bms.port,
        'baudrate': bms.baudrate,
        'has_data': bool(bms.get_data()),
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    print("🚀 Starting Simple BMS API...")
    
    if bms.start():
        print("✅ BMS reader started successfully")
        try:
            app.run(host='0.0.0.0', port=5000, debug=False)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down...")
        finally:
            bms.stop()
    else:
        print("❌ Failed to start BMS reader")