import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async

class LoRaConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Add this client to serial reader's tracking
        from .serial_reader import serial_reader
        await sync_to_async(serial_reader.add_websocket_client)(self)
        
        await self.accept()

    async def disconnect(self, close_code):
        # Remove this client from serial reader's tracking
        from .serial_reader import serial_reader
        await sync_to_async(serial_reader.remove_websocket_client)(self)

    async def receive(self, text_data):
        # Handle incoming messages from client (if needed)
        text_data_json = json.loads(text_data)
        message = text_data_json.get('message', '')
        
        # You can handle client messages here if needed
        if message == 'ping':
            await self.send(text_data=json.dumps({
                'message': 'pong'
            }))

    async def send(self, text_data=None, bytes_data=None, close=False):
        """Override send to handle both sync and async calls"""
        if text_data:
            await super().send(text_data=text_data)