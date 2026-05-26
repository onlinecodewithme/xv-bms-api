#!/usr/bin/env python3
"""
Serial Debug Tool - Monitor raw data from NodeMCU
This tool directly connects to the serial port and shows all incoming data
"""

import serial
import time
import sys
from datetime import datetime
from pathlib import Path

# Add project root to Python path for imports
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.utils.device_detector import NodeMCUDetector

def monitor_serial_data(port_path, baudrate=115200, duration=30):
    """
    Monitor serial port and display all incoming data
    
    Args:
        port_path: Serial port path
        baudrate: Baud rate for connection
        duration: How long to monitor (seconds)
    """
    try:
        print(f"🔍 Connecting to {port_path} at {baudrate} baud...")
        print(f"⏱️  Monitoring for {duration} seconds...")
        print("="*60)
        print("📡 Raw Serial Data (press Ctrl+C to stop early):")
        print("="*60)
        
        with serial.Serial(port_path, baudrate, timeout=1) as ser:
            # Clear any existing data
            ser.reset_input_buffer()
            
            start_time = time.time()
            data_count = 0
            
            while time.time() - start_time < duration:
                try:
                    if ser.in_waiting > 0:
                        # Read available data
                        raw_data = ser.read(ser.in_waiting)
                        
                        if raw_data:
                            data_count += 1
                            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                            
                            # Try to decode as text
                            try:
                                text_data = raw_data.decode('utf-8', errors='ignore').strip()
                                if text_data:
                                    print(f"[{timestamp}] TEXT: '{text_data}'")
                            except:
                                pass
                            
                            # Show raw bytes
                            hex_data = ' '.join([f'{b:02x}' for b in raw_data])
                            print(f"[{timestamp}] HEX:  {hex_data}")
                            print(f"[{timestamp}] LEN:  {len(raw_data)} bytes")
                            print("-" * 40)
                    
                    time.sleep(0.1)
                    
                except KeyboardInterrupt:
                    print("\n⏹️  Monitoring stopped by user")
                    break
                except Exception as e:
                    print(f"❌ Error reading data: {e}")
                    time.sleep(0.5)
            
            print("="*60)
            print(f"📊 Summary: Received {data_count} data packets in {duration} seconds")
            
            if data_count == 0:
                print("⚠️  No data received from the device")
                print("💡 Possible reasons:")
                print("   - NodeMCU is not programmed to send data")
                print("   - Wrong baud rate")
                print("   - Device is not actually sending data")
                print("   - Connection issues")
            
    except serial.SerialException as e:
        print(f"❌ Serial connection failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False
    
    return True

def test_different_baud_rates(port_path):
    """Test different baud rates to see if we get data"""
    baud_rates = [9600, 19200, 38400, 57600, 115200, 230400]
    
    print(f"🔧 Testing different baud rates on {port_path}...")
    print("="*50)
    
    for baud in baud_rates:
        print(f"\n📡 Testing {baud} baud...")
        try:
            with serial.Serial(port_path, baud, timeout=2) as ser:
                ser.reset_input_buffer()
                time.sleep(1)  # Wait for data
                
                if ser.in_waiting > 0:
                    data = ser.read(ser.in_waiting)
                    try:
                        text = data.decode('utf-8', errors='ignore').strip()
                        if text and len(text) > 3:  # Meaningful data
                            print(f"✅ Got data at {baud} baud: '{text[:50]}...'")
                            return baud
                        else:
                            print(f"⚠️  Raw data at {baud}: {data[:20]}")
                    except:
                        print(f"⚠️  Binary data at {baud}: {len(data)} bytes")
                else:
                    print(f"❌ No data at {baud} baud")
        except Exception as e:
            print(f"❌ Error at {baud} baud: {e}")
    
    print("\n❌ No meaningful data found at any baud rate")
    return None

def main():
    """Main debugging function"""
    print("🔍 Serial Data Debug Tool")
    print("="*50)
    
    # Auto-detect NodeMCU
    detector = NodeMCUDetector()
    result = detector.auto_detect_nodemcu(test_communication=False)
    
    if not result:
        print("❌ No NodeMCU device detected!")
        return
    
    port_path = result['device']
    print(f"✅ NodeMCU detected: {port_path}")
    print(f"   Description: {result['description']}")
    print(f"   Confidence: {result['confidence_score']:.2f}")
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--test-bauds":
            # Test different baud rates
            best_baud = test_different_baud_rates(port_path)
            if best_baud:
                print(f"\n🎯 Best baud rate appears to be: {best_baud}")
            return
        elif sys.argv[1] == "--quick":
            duration = 10
        elif sys.argv[1].isdigit():
            duration = int(sys.argv[1])
        else:
            duration = 30
    else:
        duration = 30
    
    # Monitor the serial port
    print(f"\n📡 Starting serial monitoring...")
    success = monitor_serial_data(port_path, 115200, duration)
    
    if not success:
        print("\n🔧 Trying different baud rates...")
        test_different_baud_rates(port_path)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ["--help", "-h"]:
        print("Usage:")
        print("  python debug_serial.py              # Monitor for 30 seconds")
        print("  python debug_serial.py 60           # Monitor for 60 seconds") 
        print("  python debug_serial.py --quick      # Monitor for 10 seconds")
        print("  python debug_serial.py --test-bauds # Test different baud rates")
        sys.exit(0)
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Debug session ended")