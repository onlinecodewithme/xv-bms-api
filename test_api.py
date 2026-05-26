#!/usr/bin/env python3
"""
Test script for BMS Serial Data API
This script tests the API endpoints without requiring a physical NodeMCU connection.
"""

import requests
import json
import time
import sys
from datetime import datetime

# API base URL
BASE_URL = "http://localhost:5000"

def print_header(title):
    """Print a formatted header"""
    print("\n" + "="*50)
    print(f" {title}")
    print("="*50)

def print_response(response_name, response):
    """Print formatted API response"""
    print(f"\n{response_name}:")
    print(f"Status Code: {response.status_code}")
    print("Response:")
    try:
        print(json.dumps(response.json(), indent=2))
    except:
        print(response.text)

def test_api_endpoints():
    """Test all API endpoints"""
    
    print_header("BMS Serial Data API Test Suite")
    print(f"Testing API at: {BASE_URL}")
    print(f"Test started at: {datetime.now().isoformat()}")
    
    try:
        # Test 1: Home endpoint
        print_header("Test 1: Home Endpoint")
        response = requests.get(f"{BASE_URL}/")
        print_response("GET /", response)
        
        # Test 2: Connection status
        print_header("Test 2: Connection Status")
        response = requests.get(f"{BASE_URL}/bms/status")
        print_response("GET /bms/status", response)
        
        # Test 3: Health check
        print_header("Test 3: Health Check")
        response = requests.get(f"{BASE_URL}/health")
        print_response("GET /health", response)
        
        # Test 4: Get BMS data
        print_header("Test 4: BMS Data")
        response = requests.get(f"{BASE_URL}/bms/data")
        print_response("GET /bms/data", response)
        
        # Test 5: Manual connect (may fail without hardware)
        print_header("Test 5: Manual Connect")
        response = requests.post(f"{BASE_URL}/bms/connect")
        print_response("POST /bms/connect", response)
        
        # Wait a bit for data to potentially come through
        print("\nWaiting 3 seconds for potential data...")
        time.sleep(3)
        
        # Test 6: Get BMS data again after connect attempt
        print_header("Test 6: BMS Data After Connect")
        response = requests.get(f"{BASE_URL}/bms/data")
        print_response("GET /bms/data", response)
        
        # Test 7: Disconnect
        print_header("Test 7: Manual Disconnect")
        response = requests.post(f"{BASE_URL}/bms/disconnect")
        print_response("POST /bms/disconnect", response)
        
        # Test 8: Invalid endpoint (404 test)
        print_header("Test 8: Invalid Endpoint")
        response = requests.get(f"{BASE_URL}/invalid/endpoint")
        print_response("GET /invalid/endpoint", response)
        
        print_header("Test Summary")
        print("✅ All API endpoints tested successfully!")
        print("📝 Check the responses above for detailed results.")
        print("\nNote: If the NodeMCU is not connected, some endpoints")
        print("may return 'no_data' status, which is expected behavior.")
        
    except requests.ConnectionError:
        print("❌ Error: Could not connect to API server!")
        print(f"Make sure the server is running at {BASE_URL}")
        print("Start the server with: python app.py")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

def test_with_mock_data():
    """Test the BMS data parser with mock serial data"""
    print_header("Mock Data Parser Test")
    
    from serial_reader import BMSSerialReader
    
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

def main():
    """Main test function"""
    if len(sys.argv) > 1 and sys.argv[1] == "--parser-only":
        test_with_mock_data()
    else:
        print("🧪 Starting API endpoint tests...")
        print("💡 Use --parser-only flag to test only the data parser")
        test_api_endpoints()
        print("\n" + "="*50)
        print("Running parser tests...")
        test_with_mock_data()

if __name__ == "__main__":
    main()