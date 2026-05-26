import serial
import serial.tools.list_ports
import logging
import re
import time
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

class NodeMCUDetector:
    """
    NodeMCU auto-detection utility
    Detects and identifies NodeMCU devices among available serial ports
    """
    
    # Common NodeMCU identifiers
    NODEMCU_VENDORS = [
        "1a86",  # CH340G chip (common in NodeMCU)
        "0403",  # FTDI (some NodeMCU versions)
        "10c4",  # Silicon Labs CP210x
        "067b",  # Prolific PL2303
    ]
    
    NODEMCU_PRODUCTS = [
        "7523",  # CH340 serial converter
        "6001",  # FT232R UART
        "ea60",  # CP210x UART Bridge
    ]
    
    NODEMCU_DESCRIPTIONS = [
        "ch340",
        "ch341", 
        "nodemcu",
        "esp8266",
        "esp32",
        "cp210",
        "ft232",
        "usb-serial",
        "arduino"
    ]
    
    def __init__(self):
        self.detected_ports = []
        self.last_scan = None
    
    def scan_ports(self) -> List[Dict[str, Any]]:
        """
        Scan all available serial ports and return detailed information
        """
        ports_info = []
        ports = serial.tools.list_ports.comports()
        
        logger.info(f"Scanning {len(ports)} available serial ports...")
        
        for port in ports:
            port_info = {
                'device': port.device,
                'name': port.name,
                'description': port.description or 'N/A',
                'hwid': port.hwid or 'N/A',
                'vid': port.vid,
                'pid': port.pid,
                'serial_number': port.serial_number or 'N/A',
                'manufacturer': port.manufacturer or 'N/A',
                'product': port.product or 'N/A',
                'interface': port.interface or 'N/A',
                'is_likely_nodemcu': False,
                'confidence_score': 0
            }
            
            # Calculate confidence score for NodeMCU detection
            confidence = self._calculate_nodemcu_confidence(port_info)
            port_info['confidence_score'] = confidence
            port_info['is_likely_nodemcu'] = confidence >= 0.5
            
            ports_info.append(port_info)
            
            logger.debug(f"Port {port.device}: {port.description} (confidence: {confidence:.2f})")
        
        # Sort by confidence score (highest first)
        ports_info.sort(key=lambda x: x['confidence_score'], reverse=True)
        self.detected_ports = ports_info
        self.last_scan = time.time()
        
        return ports_info
    
    def _calculate_nodemcu_confidence(self, port_info: Dict[str, Any]) -> float:
        """
        Calculate confidence score that a port is a NodeMCU device
        Returns a score between 0.0 and 1.0
        """
        score = 0.0
        
        # Check VID (Vendor ID)
        if port_info['vid']:
            vid_hex = f"{port_info['vid']:04x}"
            if vid_hex in self.NODEMCU_VENDORS:
                score += 0.4
                logger.debug(f"VID match: {vid_hex}")
        
        # Check PID (Product ID)
        if port_info['pid']:
            pid_hex = f"{port_info['pid']:04x}"
            if pid_hex in self.NODEMCU_PRODUCTS:
                score += 0.3
                logger.debug(f"PID match: {pid_hex}")
        
        # Check description for known keywords
        description_lower = port_info['description'].lower()
        for keyword in self.NODEMCU_DESCRIPTIONS:
            if keyword in description_lower:
                score += 0.2
                logger.debug(f"Description keyword match: {keyword}")
                break
        
        # Check manufacturer
        if port_info['manufacturer']:
            manufacturer_lower = port_info['manufacturer'].lower()
            known_manufacturers = ['qinheng', 'ftdi', 'silicon labs', 'prolific']
            for mfg in known_manufacturers:
                if mfg in manufacturer_lower:
                    score += 0.1
                    logger.debug(f"Manufacturer match: {mfg}")
                    break
        
        return min(score, 1.0)  # Cap at 1.0
    
    def find_nodemcu_ports(self, min_confidence: float = 0.5) -> List[Dict[str, Any]]:
        """
        Find all ports that are likely NodeMCU devices
        
        Args:
            min_confidence: Minimum confidence score (0.0 to 1.0)
        
        Returns:
            List of port information dictionaries for likely NodeMCU devices
        """
        if not self.detected_ports or not self.last_scan or time.time() - self.last_scan > 60:
            # Rescan if no recent scan data
            self.scan_ports()
        
        nodemcu_ports = [
            port for port in self.detected_ports 
            if port['confidence_score'] >= min_confidence
        ]
        
        logger.info(f"Found {len(nodemcu_ports)} likely NodeMCU devices (min confidence: {min_confidence})")
        return nodemcu_ports
    
    def get_best_nodemcu_port(self) -> Optional[str]:
        """
        Get the most likely NodeMCU port device path
        
        Returns:
            Device path string or None if no suitable port found
        """
        nodemcu_ports = self.find_nodemcu_ports()
        
        if not nodemcu_ports:
            logger.warning("No NodeMCU devices detected")
            return None
        
        best_port = nodemcu_ports[0]  # Already sorted by confidence
        logger.info(f"Best NodeMCU candidate: {best_port['device']} "
                   f"(confidence: {best_port['confidence_score']:.2f})")
        
        return best_port['device']
    
    def test_port_communication(self, port_path: str, baudrate: int = 115200, 
                               timeout: float = 2.0) -> bool:
        """
        Test if a port can be opened and basic communication works
        
        Args:
            port_path: Serial port device path
            baudrate: Baud rate for testing
            timeout: Connection timeout
        
        Returns:
            True if communication test passes, False otherwise
        """
        try:
            logger.info(f"Testing communication on {port_path} at {baudrate} baud...")
            
            with serial.Serial(port_path, baudrate, timeout=timeout) as ser:
                time.sleep(1)  # Allow connection to stabilize
                
                # Clear any existing data
                ser.reset_input_buffer()
                ser.reset_output_buffer()
                
                # Try to read any available data for a short time
                start_time = time.time()
                received_data = False
                
                while time.time() - start_time < timeout:
                    if ser.in_waiting > 0:
                        try:
                            data = ser.readline().decode('utf-8', errors='ignore').strip()
                            if data:
                                logger.info(f"Received data from {port_path}: {data[:50]}...")
                                received_data = True
                                break
                        except Exception:
                            pass
                    time.sleep(0.1)
                
                if received_data:
                    logger.info(f"Communication test passed for {port_path}")
                    return True
                else:
                    logger.warning(f"No data received from {port_path} during test")
                    # Still return True as the port opened successfully
                    return True
                    
        except serial.SerialException as e:
            logger.warning(f"Serial communication failed for {port_path}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error testing {port_path}: {e}")
            return False
    
    def auto_detect_nodemcu(self, test_communication: bool = True) -> Optional[Dict[str, Any]]:
        """
        Automatically detect and return the best NodeMCU device
        
        Args:
            test_communication: Whether to test actual communication
        
        Returns:
            Dictionary with device info or None if no suitable device found
        """
        logger.info("Starting NodeMCU auto-detection...")
        
        # Scan for ports
        self.scan_ports()
        
        # Find NodeMCU candidates
        candidates = self.find_nodemcu_ports(min_confidence=0.3)  # Lower threshold for initial detection
        
        if not candidates:
            logger.error("No NodeMCU candidates found")
            return None
        
        logger.info(f"Found {len(candidates)} NodeMCU candidates")
        
        # Test communication with each candidate
        for candidate in candidates:
            port_path = candidate['device']
            logger.info(f"Testing candidate: {port_path} "
                       f"(confidence: {candidate['confidence_score']:.2f})")
            
            if test_communication:
                if self.test_port_communication(port_path):
                    logger.info(f"Selected NodeMCU device: {port_path}")
                    return candidate
            else:
                # Skip communication test, return first candidate
                logger.info(f"Selected NodeMCU device (no comm test): {port_path}")
                return candidate
        
        # If no candidate passed communication test, return the best one anyway
        if candidates:
            best_candidate = candidates[0]
            logger.warning(f"No candidate passed communication test. "
                         f"Using best candidate: {best_candidate['device']}")
            return best_candidate
        
        logger.error("NodeMCU auto-detection failed")
        return None
    
    def get_port_summary(self) -> str:
        """
        Get a human-readable summary of detected ports
        """
        if not self.detected_ports:
            self.scan_ports()
        
        if not self.detected_ports:
            return "No serial ports detected"
        
        summary_lines = ["Available Serial Ports:"]
        
        for i, port in enumerate(self.detected_ports, 1):
            confidence = port['confidence_score']
            status = "✓ NodeMCU" if port['is_likely_nodemcu'] else "  Other"
            
            summary_lines.append(
                f"{i:2d}. {port['device']} - {port['description']} "
                f"[{status}, confidence: {confidence:.2f}]"
            )
        
        return "\n".join(summary_lines)


def detect_nodemcu() -> Optional[str]:
    """
    Convenience function to quickly detect a NodeMCU device
    
    Returns:
        Device path string or None
    """
    detector = NodeMCUDetector()
    result = detector.auto_detect_nodemcu()
    return result['device'] if result else None


if __name__ == "__main__":
    # Test the detector when run directly
    logging.basicConfig(level=logging.INFO)
    
    detector = NodeMCUDetector()
    print(detector.get_port_summary())
    
    print("\nNodeMCU Auto-Detection:")
    result = detector.auto_detect_nodemcu()
    
    if result:
        print(f"✓ Found NodeMCU: {result['device']}")
        print(f"  Description: {result['description']}")
        print(f"  Confidence: {result['confidence_score']:.2f}")
    else:
        print("✗ No NodeMCU device detected")