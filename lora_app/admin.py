from django.contrib import admin
from .models import LoRaDevice, LoRaMessage, DeviceStatistics

@admin.register(LoRaDevice)
class LoRaDeviceAdmin(admin.ModelAdmin):
    list_display = ['device_id', 'name', 'first_seen', 'last_seen', 'is_active']
    list_filter = ['is_active', 'first_seen']
    search_fields = ['device_id', 'name']

@admin.register(LoRaMessage)
class LoRaMessageAdmin(admin.ModelAdmin):
    list_display = ['device', 'message_preview', 'rssi', 'snr', 'timestamp']
    list_filter = ['timestamp', 'device']
    search_fields = ['message', 'device__device_id']
    
    def message_preview(self, obj):
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    message_preview.short_description = 'Message'

@admin.register(DeviceStatistics)
class DeviceStatisticsAdmin(admin.ModelAdmin):
    list_display = ['device', 'total_messages', 'avg_rssi', 'avg_snr', 'last_message_time']
    readonly_fields = ['device', 'total_messages', 'avg_rssi', 'avg_snr', 'last_message_time']