#!/usr/bin/env python3
"""
Test script for BMS Serial Data API (Updated for new structure)
This script tests the API endpoints and NodeMCU detection functionality.
"""

import requests
import json
import time
import sys
import os
from datetime import datetime
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# API base URL
BASE_URL = "http://localhost:5000"

def print_header(title):
    """Print a formatted header"""
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60)

def print_response(response_name, response):
    """Print formatted API response"""
    print(f"\n{response_name}:")
    print(f"Status Code: {response.status_code}")
    print("Response:")
    try:
        print(json.dumps(response.json(), indent=2))
    except:
        print(response.text)

def test_device_detection():
    """Test NodeMCU device detection functionality"""
    print_header("NodeMCU Device Detection Test")
    
    try:
        from src.utils.device_detector import NodeMCUDetector
        
        detector = NodeMCUDetector()
        print("Scanning for available serial ports...")
        
        # Get port summary
        summary = detector.get_port_summary()
        print(f"\n{summary}")
        
        # Try auto-detection
        print("\nPerforming NodeMCU auto-detection...")
        result = detector.auto_detect_nodemcu(test_communication=False)
        
        if result:
            print(f"✓ NodeMCU detected: {result['device']}")
            print(f"  Description: {result['description']}")
            print(f"  Confidence: {result['confidence_score']:.2f}")
            print(f"  VID:PID: {result['vid']:04x}:{result['pid']:04x}" if result['vid'] and result['pid'] else "  VID:PID: N/A")
        else:
            print("✗ No NodeMCU device detected")
            
    except ImportError as e:
        print(f"Error importing detection module: {e}")
    except Exception as e:
        print(f"Error in device detection: {e}")

def test_api_endpoints():
    """Test all API endpoints"""
    
    print_header("BMS Serial Data API Test Suite v1.1.0")
    print(f"Testing API at: {BASE_URL}")
    print(f"Test started at: {datetime.now().isoformat()}")
    
    try:
        # Test 1: Home endpoint
        print_header("Test 1: Home Endpoint")
        response = requests.get(f"{BASE_URL}/")
        print_response("GET /", response)
        
        # Test 2: Port scanning
        print_header("Test 2: Available Ports")
        response = requests.get(f"{BASE_URL}/bms/ports")
        print_response("GET /bms/ports", response)
        
        # Test 3: NodeMCU Detection
        print_header("Test 3: NodeMCU Detection")
        response = requests.get(f"{BASE_URL}/bms/detect")
        print_response("GET /bms/detect", response)
        
        # Test 4: Connection status
        print_header("Test 4: Connection Status")
        response = requests.get(f"{BASE_URL}/bms/status")
        print_response("GET /bms/status", response)
        
        # Test 5: Health check
        print_header("Test 5: Health Check")
        response = requests.get(f"{BASE_URL}/health")
        print_response("GET /health", response)
        
        # Test 6: Get BMS data
        print_header("Test 6: BMS Data")
        response = requests.get(f"{BASE_URL}/bms/data")
        print_response("GET /bms/data", response)
        
        # Test 7: Manual connect
        print_header("Test 7: Manual Connect")
        response = requests.post(f"{BASE_URL}/bms/connect")
        print_response("POST /bms/connect", response)
        
        # Wait for potential data
        print("\nWaiting 3 seconds for potential data...")
        time.sleep(3)
        
        # Test 8: Get BMS data after connect
        print_header("Test 8: BMS Data After Connect")
        response = requests.get(f"{BASE_URL}/bms/data")
        print_response("GET /bms/data", response)
        
        # Test 9: Reconnect
        print_header("Test 9: Reconnect")
        response = requests.post(f"{BASE_URL}/bms/reconnect")
        print_response("POST /bms/reconnect", response)
        
        # Test 10: Disconnect
        print_header("Test 10: Disconnect")
        response = requests.post(f"{BASE_URL}/bms/disconnect")
        print_response("POST /bms/disconnect", response)
        
        # Test 11: Invalid endpoint (404 test)
        print_header("Test 11: Invalid Endpoint")
        response = requests.get(f"{BASE_URL}/invalid/endpoint")
        print_response("GET /invalid/endpoint", response)
        
        print_header("API Test Summary")
        print("✅ All API endpoints tested successfully!")
        print("📝 Check the responses above for detailed results.")
        print("\nNote: If the NodeMCU is not connected, some endpoints")
        print("may return 'no_data' status, which is expected behavior.")
        
    except requests.ConnectionError:
        print("❌ Error: Could not connect to API server!")
        print(f"Make sure the server is running at {BASE_URL}")
        print("Start the server with: python main.py")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

def test_with_mock_data():
    """Test the BMS data parser with mock serial data"""
    print_header("Mock Data Parser Test")
    
    try:
        from src.bms_serial.bms_reader import BMSSerialReader
        
        reader = BMSSerialReader()
        
        # Test JSON format
        json_data = '{"voltage":12.5,"current":2.3,"temperature":25.5,"soc":85.2,"status":"charging"}'
        parsed = reader.parse_bms_data(json_data)
        print("JSON Format Test:")
        print(json.dumps(parsed, indent=2))
        
        # Test CSV format
        csv_data = "12.5,2.3,25.5,85.2,charging"
        parsed = reader.parse_bms_data(csv_data)
        print("\nCSV Format Test:")
        print(json.dumps(parsed, indent=2))
        
        # Test invalid data
        invalid_data = "invalid,data,format"
        parsed = reader.parse_bms_data(invalid_data)
        print("\nInvalid Data Test:")
        print(json.dumps(parsed, indent=2))
        
    except ImportError as e:
        print(f"Error importing BMS reader: {e}")
    except Exception as e:
        print(f"Error in parser test: {e}")

def test_specific_port(port_path):
    """Test connection to a specific port"""
    print_header(f"Testing Specific Port: {port_path}")
    
    try:
        # Test via API
        connect_data = {"port": port_path}
        response = requests.post(f"{BASE_URL}/bms/connect", json=connect_data)
        print_response(f"POST /bms/connect (port: {port_path})", response)
        
        if response.status_code == 200:
            # Wait for data
            print("Waiting 5 seconds for data...")
            time.sleep(5)
            
            # Check data
            response = requests.get(f"{BASE_URL}/bms/data")
            print_response("GET /bms/data", response)
            
            # Disconnect
            response = requests.post(f"{BASE_URL}/bms/disconnect")
            print_response("POST /bms/disconnect", response)
            
    except Exception as e:
        print(f"Error testing port {port_path}: {e}")

def main():
    """Main test function"""
    print("🧪 BMS Serial Data API - Comprehensive Test Suite")
    print("=" * 60)
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--detect-only":
            test_device_detection()
        elif sys.argv[1] == "--parser-only":
            test_with_mock_data()
        elif sys.argv[1] == "--port" and len(sys.argv) > 2:
            test_specific_port(sys.argv[2])
        else:
            print("Usage:")
            print("  python test_api.py                 # Full test suite")
            print("  python test_api.py --detect-only   # Device detection only")
            print("  python test_api.py --parser-only   # Parser tests only")
            print("  python test_api.py --port <path>   # Test specific port")
    else:
        print("Running full test suite...")
        print("💡 Use --detect-only, --parser-only, or --port <path> for specific tests")
        
        # Run device detection first
        test_device_detection()
        
        # Run API tests
        test_api_endpoints()
        
        # Run parser tests
        test_with_mock_data()

if __name__ == "__main__":
    main()