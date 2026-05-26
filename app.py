from flask import Flask, jsonify, request
from flask_cors import CORS
import logging
import atexit
from datetime import datetime
from serial_reader import BMSSerialReader
from config import Config

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Initialize BMS serial reader
bms_reader = BMSSerialReader()

# Global variable to track startup status
startup_successful = False

@app.route('/', methods=['GET'])
def home():
    """Home route with API information"""
    return jsonify({
        'message': 'BMS Serial Data API',
        'version': '1.0.0',
        'endpoints': {
            '/': 'API information',
            '/bms/data': 'Get latest BMS data',
            '/bms/status': 'Get connection status',
            '/bms/connect': 'Connect to serial port (POST)',
            '/bms/disconnect': 'Disconnect from serial port (POST)',
            '/health': 'Health check'
        },
        'timestamp': datetime.now().isoformat()
    })

@app.route('/bms/data', methods=['GET'])
def get_bms_data():
    """Get the latest BMS data"""
    try:
        data = bms_reader.get_latest_data()
        
        # Add API metadata
        response = {
            'success': True,
            'data': data,
            'api_timestamp': datetime.now().isoformat()
        }
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error getting BMS data: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/bms/status', methods=['GET'])
def get_connection_status():
    """Get the current serial connection status"""
    try:
        status = bms_reader.get_connection_status()
        
        response = {
            'success': True,
            'status': status,
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error getting connection status: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/bms/connect', methods=['POST'])
def connect_serial():
    """Manually connect to the serial port and start reading"""
    try:
        if bms_reader.start_reading():
            return jsonify({
                'success': True,
                'message': 'Successfully connected to serial port and started reading',
                'status': bms_reader.get_connection_status(),
                'timestamp': datetime.now().isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to connect to serial port',
                'timestamp': datetime.now().isoformat()
            }), 500
            
    except Exception as e:
        logger.error(f"Error connecting to serial: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/bms/disconnect', methods=['POST'])
def disconnect_serial():
    """Manually disconnect from the serial port"""
    try:
        bms_reader.stop_reading()
        
        return jsonify({
            'success': True,
            'message': 'Successfully disconnected from serial port',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error disconnecting from serial: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        connection_status = bms_reader.get_connection_status()
        
        health_status = {
            'status': 'healthy' if connection_status['connected'] else 'degraded',
            'serial_connected': connection_status['connected'],
            'serial_reading': connection_status['reading'],
            'timestamp': datetime.now().isoformat(),
            'uptime': 'running'
        }
        
        status_code = 200 if connection_status['connected'] else 503
        
        return jsonify(health_status), status_code
        
    except Exception as e:
        logger.error(f"Error in health check: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'success': False,
        'error': 'Endpoint not found',
        'message': 'The requested endpoint does not exist',
        'available_endpoints': [
            '/', '/bms/data', '/bms/status', 
            '/bms/connect', '/bms/disconnect', '/health'
        ],
        'timestamp': datetime.now().isoformat()
    }), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({
        'success': False,
        'error': 'Internal server error',
        'message': 'An unexpected error occurred',
        'timestamp': datetime.now().isoformat()
    }), 500

def cleanup_on_exit():
    """Clean up resources when the application exits"""
    logger.info("Shutting down application...")
    bms_reader.stop_reading()

# Register cleanup function
atexit.register(cleanup_on_exit)

def initialize_bms_connection():
    """Initialize BMS connection on startup"""
    global startup_successful
    
    logger.info("Initializing BMS serial connection...")
    
    if bms_reader.start_reading():
        logger.info("BMS serial connection initialized successfully")
        startup_successful = True
    else:
        logger.warning("Failed to initialize BMS serial connection on startup")
        logger.info("You can manually connect using the /bms/connect endpoint")
        startup_successful = False

if __name__ == '__main__':
    try:
        # Initialize BMS connection
        initialize_bms_connection()
        
        # Start Flask application
        logger.info(f"Starting Flask application on {Config.FLASK_HOST}:{Config.FLASK_PORT}")
        
        app.run(
            host=Config.FLASK_HOST,
            port=Config.FLASK_PORT,
            debug=Config.DEBUG
        )
        
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
    finally:
        cleanup_on_exit()