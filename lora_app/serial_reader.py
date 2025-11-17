import serial
import threading
import logging
import time
from django.utils import timezone
from django.db.models import Avg

from .models import LoRaDevice, LoRaMessage, DeviceStatistics

logger = logging.getLogger(__name__)

class SerialReader:
    def __init__(self, port='COM3', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.is_reading = False
        self.websocket_clients = set()
    
    def start_reading(self):
        """Start reading from serial port with error handling"""
        try:
            self.serial_conn = serial.Serial(
                self.port,
                self.baudrate,
                timeout=1,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE
            )
            self.is_reading = True
            
            # Start background thread
            thread = threading.Thread(target=self._read_serial, daemon=True)
            thread.start()
            
            logger.info(f"✅ Serial reading started successfully on {self.port}")
            return True
            
        except serial.SerialException as e:
            logger.warning(f"⚠️ Could not open serial port {self.port}: {e}")
            logger.info("💡 This is normal if ESP32 is not connected yet")
            logger.info("💡 The system will work in API-only mode")
            return False
        except Exception as e:
            logger.error(f"❌ Unexpected error starting serial reading: {e}")
            return False
    
    def _read_serial(self):
        """Read data from serial port in background thread"""
        while self.is_reading:
            try:
                if self.serial_conn and self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode('utf-8').strip()
                    if line:
                        self.process_serial_data(line)
            except Exception as e:
                logger.error(f"Error reading serial: {e}")
                # Try to reconnect after error
                time.sleep(5)
                if self.is_reading:
                    self.start_reading()
                break
    
    def process_serial_data(self, raw_data: str):
        """Process incoming serial data"""
        logger.info(f"📡 Raw serial data: {raw_data}")
        
        try:
            # Parse the data
            message_data = self.parse_lora_message(raw_data)
            if message_data:
                # Save to database
                lora_message = save_lora_message(message_data)
                
                # Broadcast via WebSocket
                self.broadcast_message(message_data)
                
        except Exception as e:
            logger.error(f"Error processing serial data: {e}")
    
    def parse_lora_message(self, data: str):
        """Parse LoRa message from serial data"""
        # Format: "TX_DEVICE:RSSI:SNR:MESSAGE"
        if data.startswith('TX_DEVICE:'):
            parts = data.split(':', 3)
            if len(parts) == 4:
                return {
                    'device_id': parts[0].replace('TX_DEVICE:', '').strip(),
                    'rssi': int(parts[1]) if parts[1] and parts[1].strip() else None,
                    'snr': float(parts[2]) if parts[2] and parts[2].strip() else None,
                    'message': parts[3].strip(),
                    'packet_size': len(parts[3].strip())
                }
        
        # Alternative format with RSSI/SNR in text
        elif 'RSSI:' in data and 'SNR:' in data:
            try:
                # Extract components
                import re
                rssi_match = re.search(r'RSSI:\s*(-?\d+)', data)
                snr_match = re.search(r'SNR:\s*(-?\d+\.?\d*)', data)
                message_match = re.search(r"Message:\s*(.+)", data)
                
                if message_match:
                    return {
                        'device_id': 'UNKNOWN',
                        'rssi': int(rssi_match.group(1)) if rssi_match else None,
                        'snr': float(snr_match.group(1)) if snr_match else None,
                        'message': message_match.group(1).strip(),
                        'packet_size': len(message_match.group(1).strip())
                    }
            except Exception as e:
                logger.error(f"Error parsing alternative format: {e}")
        
        # Simple message format
        return {
            'device_id': 'UNKNOWN',
            'rssi': None,
            'snr': None,
            'message': data,
            'packet_size': len(data)
        }
    
    def add_websocket_client(self, client):
        """Add WebSocket client to tracking"""
        self.websocket_clients.add(client)
        logger.info(f"WebSocket client added. Total: {len(self.websocket_clients)}")
    
    def remove_websocket_client(self, client):
        """Remove WebSocket client from tracking"""
        if client in self.websocket_clients:
            self.websocket_clients.remove(client)
            logger.info(f"WebSocket client removed. Total: {len(self.websocket_clients)}")
    
    def broadcast_message(self, message_data: dict):
        """Broadcast message to all connected WebSocket clients"""
        import json
        from asgiref.sync import async_to_sync
        
        message_data['timestamp'] = timezone.now().isoformat()
        message_json = json.dumps({
            'message': message_data
        })
        
        disconnected_clients = set()
        
        for client in self.websocket_clients:
            try:
                async_to_sync(client.send)(message_json)
            except Exception as e:
                logger.error(f"Error sending to WebSocket client: {e}")
                disconnected_clients.add(client)
        
        # Remove disconnected clients
        for client in disconnected_clients:
            self.remove_websocket_client(client)

def save_lora_message(message_data: dict):
    """Save LoRa message to database"""
    try:
        # Get or create device
        device, created = LoRaDevice.objects.get_or_create(
            device_id=message_data['device_id'],
            defaults={
                'name': f"Device {message_data['device_id']}",
                'description': 'Auto-detected device'
            }
        )
        
        # Update device status
        device.last_seen = timezone.now()
        device.is_active = True
        device.save()
        
        # Create message
        lora_message = LoRaMessage.objects.create(
            device=device,
            message=message_data['message'],
            rssi=message_data['rssi'],
            snr=message_data['snr'],
            packet_size=message_data['packet_size']
        )
        
        # Update statistics
        stats, _ = DeviceStatistics.objects.get_or_create(device=device)
        stats.total_messages += 1
        stats.last_message_time = timezone.now()
        
        # Update averages
        device_messages = LoRaMessage.objects.filter(device=device)
        if message_data['rssi'] is not None:
            stats.avg_rssi = device_messages.aggregate(Avg('rssi'))['rssi__avg']
        if message_data['snr'] is not None:
            stats.avg_snr = device_messages.aggregate(Avg('snr'))['snr__avg']
        
        stats.save()
        
        logger.info(f"💾 Saved message from {message_data['device_id']}: {message_data['message']}")
        return lora_message
        
    except Exception as e:
        logger.error(f"❌ Error saving to database: {e}")
        return None

# Global serial reader instance
serial_reader = SerialReader()

def start_serial_reading():
    """Start serial reading (called from apps.py)"""
    return serial_reader.start_reading()