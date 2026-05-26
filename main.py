#!/usr/bin/env python3
"""
BMS Serial Data API - Main Application Entry Point
"""

import sys
import os
import logging
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

# Import configuration and create app
from config.settings import Config
from src.api.routes import create_app, initialize_bms_connection

def setup_logging(config):
    """Setup logging configuration"""
    log_level = getattr(logging, config.LOG_LEVEL, logging.INFO)
    
    # Create logs directory if it doesn't exist
    if config.ENABLE_FILE_LOGGING:
        os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)
    
    # Configure logging format
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Setup root logger
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=[]
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(logging.Formatter(log_format))
    logging.getLogger().addHandler(console_handler)
    
    # File handler (if enabled)
    if config.ENABLE_FILE_LOGGING:
        try:
            file_handler = logging.FileHandler(config.LOG_FILE)
            file_handler.setLevel(log_level)
            file_handler.setFormatter(logging.Formatter(log_format))
            logging.getLogger().addHandler(file_handler)
            logging.info(f"Logging to file: {config.LOG_FILE}")
        except Exception as e:
            logging.warning(f"Failed to setup file logging: {e}")

def main():
    """Main application entry point"""
    try:
        # Setup logging
        setup_logging(Config)
        logger = logging.getLogger(__name__)
        
        logger.info("="*50)
        logger.info("BMS Serial Data API v1.1.0")
        logger.info("="*50)
        
        # Create Flask application
        app = create_app(Config)
        
        # Initialize BMS connection
        initialize_bms_connection(app.bms_reader, Config)
        
        # Start Flask application
        logger.info(f"Starting Flask application on {Config.FLASK_HOST}:{Config.FLASK_PORT}")
        logger.info("Press Ctrl+C to stop the server")
        
        app.run(
            host=Config.FLASK_HOST,
            port=Config.FLASK_PORT,
            debug=Config.DEBUG,
            use_reloader=False  # Disable reloader to avoid issues with threading
        )
        
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()