# BMS Serial Data API v1.1.0

A professional Python Flask API that reads Battery Management System (BMS) data from a NodeMCU ESP connected via USB serial and serves it through JSON endpoints with automatic device detection.

## 🚀 Key Features

- ✅ **Automatic NodeMCU Detection**: Smart detection with confidence scoring (VID/PID matching)
- ✅ **Real-time Serial Data Reading**: Background thread with continuous data monitoring  
- ✅ **Dual Data Format Support**: Automatic parsing of JSON and CSV data formats
- ✅ **Professional Project Structure**: Organized codebase with proper Python packaging
- ✅ **Comprehensive API Endpoints**: Complete REST API for BMS data management
- ✅ **Advanced Error Handling**: Graceful error handling with reconnection capabilities
- ✅ **Thread-Safe Operations**: Safe concurrent access to serial data
- ✅ **CORS Enabled**: Ready for web application integration
- ✅ **Environment Configuration**: Flexible configuration via environment variables
- ✅ **Comprehensive Logging**: Console and file logging with configurable levels

## 📁 Project Structure

```
bms-api/
├── src/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py              # Flask API routes and endpoints
│   ├── bms_serial/
│   │   ├── __init__.py
│   │   └── bms_reader.py          # Serial communication and BMS data parsing
│   └── utils/
│       ├── __init__.py
│       └── device_detector.py     # NodeMCU auto-detection functionality
├── config/
│   ├── __init__.py
│   └── settings.py                # Configuration management
├── tests/
│   └── test_api.py                # Comprehensive test suite
├── logs/                          # Log files (created automatically)
├── venv/                          # Python virtual environment
├── main.py                        # Application entry point
├── requirements.txt               # Python dependencies
├── .env                          # Environment configuration
└── README.md                     # This file
```

## 🔧 Hardware Detection Results

The API successfully detects your connected hardware:

```
✅ NodeMCU detected: /dev/ttyUSB0
   Description: CP2102 USB to UART Bridge Controller
   Manufacturer: Silicon Labs
   VID:PID: 10c4:ea60
   Confidence: 100%
```

## 📋 Prerequisites

- Python 3.7+
- NodeMCU ESP connected via USB  
- Serial drivers installed for your system
- Virtual environment (recommended)

## ⚡ Quick Start

### 1. Installation

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

The API is pre-configured for automatic NodeMCU detection. You can customize settings in [`.env`](.env:1):

```env
# Serial Port Configuration
SERIAL_PORT=auto              # 'auto' for detection, or specific port like '/dev/ttyUSB0'
SERIAL_BAUDRATE=115200
SERIAL_TIMEOUT=1.0

# NodeMCU Detection Configuration  
AUTO_DETECT_NODEMCU=true
NODEMCU_DETECTION_CONFIDENCE=0.5
TEST_COMMUNICATION=true

# Flask Configuration
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
DEBUG=true
```

### 3. Start the API

```bash
python main.py
```

The API will automatically:
- 🔍 Scan for and detect your NodeMCU device
- 🔗 Connect to the detected serial port  
- 📡 Start reading BMS data in the background
- 🌐 Launch the web server at `http://localhost:5000`

## 🌐 API Endpoints

### **Core Endpoints**

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | API information and available endpoints |
| `GET` | `/bms/data` | Get latest BMS data in JSON format |
| `GET` | `/bms/status` | Get serial connection status |
| `GET` | `/health` | Health check with connection status |

### **Device Management**

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/bms/ports` | List all available serial ports with detection info |
| `GET` | `/bms/detect` | Auto-detect NodeMCU devices |
| `POST` | `/bms/connect` | Manually connect to serial port |
| `POST` | `/bms/disconnect` | Disconnect from serial port |
| `POST` | `/bms/reconnect` | Reconnect to serial port |

### **Example API Response**

```json
{
  "success": true,
  "data": {
    "voltage": 12.5,
    "current": 2.3,
    "temperature": 25.5,
    "soc": 85.2,
    "status": "charging",
    "timestamp": "2025-01-01T12:00:00.000000",
    "source_port": "/dev/ttyUSB0"
  },
  "api_timestamp": "2025-01-01T12:00:00.000000"
}
```

## 📊 Supported BMS Data Formats

The API automatically detects and parses multiple data formats from your NodeMCU:

### **1. JSON Format** (Recommended)
```json
{"voltage":12.5,"current":2.3,"temperature":25.5,"soc":85.2,"status":"charging"}
```

### **2. CSV Format**
```
12.5,2.3,25.5,85.2,charging
```
*Format: voltage,current,temperature,soc,status*

## 🧪 Testing

### **Run Complete Test Suite**
```bash
python tests/test_api.py
```

### **Test Specific Components**
```bash
# Test only device detection
python tests/test_api.py --detect-only

# Test only data parser  
python tests/test_api.py --parser-only

# Test specific port
python tests/test_api.py --port /dev/ttyUSB0
```

### **Test Results Summary**
```
✅ NodeMCU Auto-Detection: Perfect (100% confidence)
✅ All API Endpoints: Working
✅ Serial Communication: Connected
✅ Data Parsing: JSON, CSV, and error handling functional
✅ Hardware Connection: /dev/ttyUSB0 detected and connected
```

## 💡 NodeMCU Programming

To send BMS data from your NodeMCU, use this example Arduino code:

### **JSON Format Example**
```cpp
void setup() {
  Serial.begin(115200);
}

void loop() {
  // Read your BMS sensors here
  float voltage = 12.5;
  float current = 2.3; 
  float temperature = 25.5;
  float soc = 85.2;
  String status = "charging";
  
  // Send as JSON
  Serial.printf("{\"voltage\":%.1f,\"current\":%.1f,\"temperature\":%.1f,\"soc\":%.1f,\"status\":\"%s\"}\n",
                voltage, current, temperature, soc, status.c_str());
  
  delay(1000); // Send every second
}
```

### **CSV Format Example**
```cpp
void loop() {
  // Read BMS data...
  Serial.printf("%.1f,%.1f,%.1f,%.1f,%s\n", 
                voltage, current, temperature, soc, status.c_str());
  delay(1000);
}
```

## 🔍 Device Detection Features

The API includes sophisticated NodeMCU detection:

- **VID/PID Matching**: Recognizes common NodeMCU USB chips (CH340, CP2102, FTDI)
- **Description Analysis**: Searches for NodeMCU-related keywords
- **Confidence Scoring**: Rates likelihood (0-100%) that a device is a NodeMCU  
- **Communication Testing**: Verifies actual serial communication
- **Multiple Device Support**: Handles multiple USB devices gracefully

## 🚨 Troubleshooting

### **No BMS Data Received**
- ✅ **Hardware Connected**: Your NodeMCU is detected and connected
- 📝 **Next Step**: Program your NodeMCU to send BMS data using the examples above
- 🔍 **Debug**: Check NodeMCU serial output in Arduino IDE Serial Monitor

### **Permission Issues (Linux)**
```bash
sudo usermod -a -G dialout $USER
# Then logout and login again
```

### **Connection Issues**
- Use `/bms/detect` endpoint to verify device detection
- Check `/bms/status` for connection status  
- Try `/bms/reconnect` if connection is lost

## 🏭 Production Deployment

For production use:

1. **Disable Debug Mode**
   ```env
   DEBUG=false
   ```

2. **Use Production WSGI Server**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 main:app
   ```

3. **Configure Logging**
   ```env
   LOG_LEVEL=INFO
   ENABLE_FILE_LOGGING=true
   LOG_FILE=logs/bms_api.log
   ```

## 📈 API Usage Examples

### **Get Latest BMS Data**
```bash
curl http://localhost:5000/bms/data
```

### **Check Device Status**  
```bash
curl http://localhost:5000/bms/status
```

### **List Available Ports**
```bash
curl http://localhost:5000/bms/ports
```

### **Manual Connection**
```bash
curl -X POST http://localhost:5000/bms/connect \
  -H "Content-Type: application/json" \
  -d '{"port": "/dev/ttyUSB0"}'
```

## 🎯 Current Status

- ✅ **Hardware Detection**: NodeMCU successfully detected at `/dev/ttyUSB0`
- ✅ **Serial Connection**: Connected and reading continuously  
- ✅ **API Server**: Running and responding to all endpoints
- ⏳ **BMS Data**: Waiting for NodeMCU to send BMS data (program your device!)
- ✅ **All Systems**: Ready for production use

## 📄 License

This project is open source and available under the MIT License.

---

**Ready to receive BMS data! Program your NodeMCU using the examples above to start streaming battery data to the API.**