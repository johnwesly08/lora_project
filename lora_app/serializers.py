from rest_framework import serializers
from .models import LoRaDevice, LoRaMessage, DeviceStatistics

class LoRaDeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoRaDevice
        fields = ['device_id', 'name', 'description', 'first_seen', 'last_seen', 'is_active']

class LoRaMessageSerializer(serializers.ModelSerializer):
    device_id = serializers.CharField(source='device.device_id', read_only=True)
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = LoRaMessage
        fields = ['id', 'device_id', 'device_name', 'message', 'rssi', 'snr', 'packet_size', 'timestamp']

class DeviceStatisticsSerializer(serializers.ModelSerializer):
    device_id = serializers.CharField(source='device.device_id', read_only=True)
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = DeviceStatistics
        fields = ['device_id', 'device_name', 'total_messages', 'avg_rssi', 'avg_snr', 'last_message_time']