from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)

class LoraAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'lora_app'
    
    def ready(self):
        # Start serial reading when Django starts, but handle errors gracefully
        try:
            from .serial_reader import start_serial_reading
            if start_serial_reading():
                logger.info("Serial reading started successfully")
            else:
                logger.warning("Serial reading failed to start - ESP32 may not be connected")
        except Exception as e:
            logger.error(f"Error starting serial reader: {e}")