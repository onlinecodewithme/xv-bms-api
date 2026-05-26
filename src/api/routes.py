from flask import Flask, jsonify, request
from flask_cors import CORS
import logging
import atexit
from datetime import datetime
from ..bms_serial.bms_reader import BMSSerialReader

logger = logging.getLogger(__name__)

def create_app(config=None):
    """
    Create and configure Flask application
    """
    # Import config here to avoid circular imports
    if config is None:
        from config.settings import Config
        config = Config
    
    app = Flask(__name__)
    CORS(app)  # Enable CORS for all routes
    
    # Initialize BMS serial reader
    bms_reader = BMSSerialReader(config)
    
    # Store reader in app context for access in routes
    app.bms_reader = bms_reader
    
    @app.route('/', methods=['GET'])
    def home():
        """Home route with API information"""
        return jsonify({
            'message': 'BMS Serial Data API',
            'version': '1.1.0',
            'endpoints': {
                '/': 'API information',
                '/bms/data': 'Get latest BMS data (complete)',
                '/bms/cells': 'Get individual cell voltages',
                '/bms/pack': 'Get pack-level data (voltage, current, SOC)',
                '/bms/temperatures': 'Get temperature sensor readings',
                '/bms/status': 'Get connection status',
                '/bms/health': 'Get battery health metrics',
                '/bms/mos': 'Get MOS status (charging/discharging)',
                '/bms/stats': 'Get battery statistics and analysis',
                '/bms/ports': 'List available serial ports',
                '/bms/connect': 'Connect to serial port (POST)',
                '/bms/disconnect': 'Disconnect from serial port (POST)',
                '/bms/reconnect': 'Reconnect to serial port (POST)',
                '/bms/detect': 'Auto-detect NodeMCU devices',
                '/health': 'Health check'
            },
            'features': {
                'auto_detection': config.AUTO_DETECT_NODEMCU,
                'configured_port': config.SERIAL_PORT,
                'current_port': bms_reader.current_port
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

    @app.route('/bms/ports', methods=['GET'])
    def get_available_ports():
        """Get information about available serial ports"""
        try:
            ports_info = bms_reader.get_available_ports()
            
            response = {
                'success': True,
                'ports': ports_info,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify(response)
            
        except Exception as e:
            logger.error(f"Error getting port information: {e}")
            return jsonify({
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/bms/detect', methods=['GET'])
    def detect_nodemcu():
        """Auto-detect NodeMCU devices"""
        try:
            # Get detection results
            detector = bms_reader.device_detector
            result = detector.auto_detect_nodemcu(test_communication=False)
            
            if result:
                response = {
                    'success': True,
                    'detected_device': result,
                    'message': f"NodeMCU detected at {result['device']}",
                    'timestamp': datetime.now().isoformat()
                }
            else:
                response = {
                    'success': False,
                    'message': 'No NodeMCU device detected',
                    'available_ports': detector.scan_ports(),
                    'timestamp': datetime.now().isoformat()
                }
            
            return jsonify(response)
            
        except Exception as e:
            logger.error(f"Error detecting NodeMCU: {e}")
            return jsonify({
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/bms/connect', methods=['POST'])
    def connect_serial():
        """Manually connect to the serial port and start reading"""
        try:
            # Get optional port from request body
            port_override = None
            if request.is_json:
                data = request.get_json()
                port_override = data.get('port')
            
            if bms_reader.start_reading(port_override):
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
                    'available_ports': bms_reader.get_available_ports(),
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

    @app.route('/bms/reconnect', methods=['POST'])
    def reconnect_serial():
        """Reconnect to the serial port"""
        try:
            if bms_reader.reconnect():
                return jsonify({
                    'success': True,
                    'message': 'Successfully reconnected to serial port',
                    'status': bms_reader.get_connection_status(),
                    'timestamp': datetime.now().isoformat()
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Failed to reconnect to serial port',
                    'timestamp': datetime.now().isoformat()
                }), 500
                
        except Exception as e:
            logger.error(f"Error reconnecting to serial: {e}")
            return jsonify({
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/bms/cells', methods=['GET'])
    def get_cell_voltages():
        """Get individual cell voltages and statistics"""
        try:
            data = bms_reader.get_latest_data()
            
            if data.get('format') != 'daly_bms' or not data.get('cell_voltages'):
                return jsonify({
                    'success': False,
                    'message': 'No cell voltage data available',
                    'timestamp': datetime.now().isoformat()
                }), 404
            
            cell_data = data['cell_voltages']
            cell_stats = data.get('cell_stats', {})
            
            response = {
                'success': True,
                'cell_voltages': cell_data,
                'statistics': cell_stats,
                'cell_count': len(cell_data),
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify(response)
            
        except Exception as e:
            logger.error(f"Error getting cell voltages: {e}")
            return jsonify({
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/bms/pack', methods=['GET'])
    def get_pack_data():
        """Get pack-level data (voltage, current, SOC, capacity)"""
        try:
            data = bms_reader.get_latest_data()
            
            if data.get('format') != 'daly_bms':
                return jsonify({
                    'success': False,
                    'message': 'No pack data available',
                    'timestamp': datetime.now().isoformat()
                }), 404
            
            pack_data = {
                'voltage': data.get('pack_voltage'),
                'current': data.get('current'),
                'power': data.get('power'),
                'soc': data.get('soc'),
                'remaining_capacity': data.get('remaining_capacity'),
                'total_capacity': data.get('total_capacity'),
                'cycles': data.get('cycles'),
                'capacity_percentage': (data.get('remaining_capacity', 0) / data.get('total_capacity', 1)) * 100 if data.get('total_capacity') else 0
            }
            
            response = {
                'success': True,
                'pack_data': pack_data,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify(response)
            
        except Exception as e:
            logger.error(f"Error getting pack data: {e}")
            return jsonify({
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/bms/temperatures', methods=['GET'])
    def get_temperatures():
        """Get temperature sensor readings"""
        try:
            data = bms_reader.get_latest_data()
            
            if data.get('format') != 'daly_bms' or not data.get('temperatures'):
                return jsonify({
                    'success': False,
                    'message': 'No temperature data available',
                    'timestamp': datetime.now().isoformat()
                }), 404
            
            temperatures = data['temperatures']
            
            # Calculate temperature statistics
            temp_values = [t['temperature'] for t in temperatures if t.get('temperature') is not None]
            temp_stats = {}
            if temp_values:
                temp_stats = {
                    'average': sum(temp_values) / len(temp_values),
                    'max': max(temp_values),
                    'min': min(temp_values),
                    'count': len(temp_values)
                }
            
            response = {
                'success': True,
                'temperatures': temperatures,
                'statistics': temp_stats,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify(response)
            
        except Exception as e:
            logger.error(f"Error getting temperatures: {e}")
            return jsonify({
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/bms/mos', methods=['GET'])
    def get_mos_status():
        """Get MOS status (charging/discharging MOSFETs)"""
        try:
            data = bms_reader.get_latest_data()
            
            if data.get('format') != 'daly_bms' or not data.get('mos_status'):
                return jsonify({
                    'success': False,
                    'message': 'No MOS status data available',
                    'timestamp': datetime.now().isoformat()
                }), 404
            
            mos_status = data['mos_status']
            
            # Add status interpretation
            status_interpretation = {
                'can_charge': mos_status.get('charging_mos', False),
                'can_discharge': mos_status.get('discharging_mos', False),
                'balancing_active': mos_status.get('balancing', False),
                'overall_status': 'normal' if mos_status.get('charging_mos') and mos_status.get('discharging_mos') else 'restricted'
            }
            
            response = {
                'success': True,
                'mos_status': mos_status,
                'interpretation': status_interpretation,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify(response)
            
        except Exception as e:
            logger.error(f"Error getting MOS status: {e}")
            return jsonify({
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/bms/stats', methods=['GET'])
    def get_battery_stats():
        """Get comprehensive battery statistics and analysis"""
        try:
            data = bms_reader.get_latest_data()
            
            if data.get('format') != 'daly_bms':
                return jsonify({
                    'success': False,
                    'message': 'No BMS statistics available',
                    'timestamp': datetime.now().isoformat()
                }), 404
            
            # Comprehensive statistics
            stats = {
                'pack_stats': {
                    'voltage': data.get('pack_voltage'),
                    'current': data.get('current'),
                    'power': data.get('power'),
                    'soc': data.get('soc'),
                    'cycles': data.get('cycles')
                },
                'cell_stats': data.get('cell_stats', {}),
                'capacity_stats': {
                    'remaining': data.get('remaining_capacity'),
                    'total': data.get('total_capacity'),
                    'used': data.get('total_capacity', 0) - data.get('remaining_capacity', 0),
                    'efficiency': (data.get('remaining_capacity', 0) / data.get('total_capacity', 1)) * 100 if data.get('total_capacity') else 0
                },
                'health_indicators': {
                    'cell_balance_quality': 'good' if data.get('cell_stats', {}).get('voltage_diff', 1000) < 50 else 'poor',
                    'temperature_status': 'normal',  # Could be enhanced with temperature thresholds
                    'mos_status': 'normal' if data.get('mos_status', {}).get('charging_mos') else 'restricted',
                    'overall_health': 'good'  # Could be calculated based on multiple factors
                },
                'device_info': data.get('device_info', {}),
                'last_update': data.get('timestamp')
            }
            
            response = {
                'success': True,
                'statistics': stats,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify(response)
            
        except Exception as e:
            logger.error(f"Error getting battery stats: {e}")
            return jsonify({
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/bms/health', methods=['GET'])
    def get_battery_health():
        """Get battery health metrics and recommendations"""
        try:
            data = bms_reader.get_latest_data()
            
            if data.get('format') != 'daly_bms':
                return jsonify({
                    'success': False,
                    'message': 'No BMS health data available',
                    'timestamp': datetime.now().isoformat()
                }), 404
            
            # Health analysis
            cell_stats = data.get('cell_stats', {})
            voltage_diff = cell_stats.get('voltage_diff', 0)
            soc = data.get('soc', 0)
            cycles = data.get('cycles', 0)
            
            # Health scoring (0-100)
            health_score = 100
            issues = []
            recommendations = []
            
            # Cell balance check
            if voltage_diff > 100:  # >100mV difference
                health_score -= 20
                issues.append('High cell voltage imbalance')
                recommendations.append('Consider cell balancing')
            elif voltage_diff > 50:  # >50mV difference
                health_score -= 10
                issues.append('Moderate cell voltage imbalance')
            
            # SOC checks
            if soc < 20:
                issues.append('Low state of charge')
                recommendations.append('Charge battery soon')
            elif soc > 90:
                issues.append('High state of charge')
            
            # Cycle count (example thresholds)
            if cycles > 500:
                health_score -= 10
                issues.append('High cycle count')
            
            health_status = {
                'overall_score': max(0, health_score),
                'status': 'excellent' if health_score >= 90 else 'good' if health_score >= 70 else 'fair' if health_score >= 50 else 'poor',
                'issues': issues,
                'recommendations': recommendations,
                'metrics': {
                    'cell_balance': {
                        'voltage_difference': voltage_diff,
                        'status': 'good' if voltage_diff < 50 else 'fair' if voltage_diff < 100 else 'poor'
                    },
                    'capacity': {
                        'efficiency': (data.get('remaining_capacity', 0) / data.get('total_capacity', 1)) * 100 if data.get('total_capacity') else 0,
                        'cycles': cycles
                    },
                    'operational': {
                        'charging_enabled': data.get('mos_status', {}).get('charging_mos', False),
                        'discharging_enabled': data.get('mos_status', {}).get('discharging_mos', False)
                    }
                }
            }
            
            response = {
                'success': True,
                'health': health_status,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify(response)
            
        except Exception as e:
            logger.error(f"Error getting battery health: {e}")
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
                'current_port': connection_status['port'],
                'auto_detection': connection_status['auto_detection_enabled'],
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
                '/', '/bms/data', '/bms/cells', '/bms/pack', '/bms/temperatures',
                '/bms/status', '/bms/health', '/bms/mos', '/bms/stats', '/bms/ports',
                '/bms/connect', '/bms/disconnect', '/bms/reconnect', '/bms/detect', '/health'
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
    
    return app


def initialize_bms_connection(bms_reader, config):
    """Initialize BMS connection on startup"""
    logger.info("Initializing BMS serial connection...")
    
    if bms_reader.start_reading():
        logger.info("BMS serial connection initialized successfully")
        return True
    else:
        logger.warning("Failed to initialize BMS serial connection on startup")
        if config.AUTO_DETECT_NODEMCU:
            logger.info("You can manually connect using the /bms/connect endpoint")
            logger.info("Or check available ports at /bms/ports")
        return False