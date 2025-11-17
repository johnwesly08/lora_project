from django.db import models

class LoRaDevice(models.Model):
    device_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    notes = models.TextField(blank=True, default='') 

    class Meta:
        db_table = 'lora_devices'

    def __str__(self):
        return f"{self.device_id} - {self.name}"

class LoRaMessage(models.Model):
    device = models.ForeignKey(LoRaDevice, on_delete=models.CASCADE, related_name='messages')
    message = models.TextField()
    rssi = models.IntegerField(null=True, blank=True)
    snr = models.FloatField(null=True, blank=True)
    packet_size = models.IntegerField(default=0)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'lora_messages'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.device.device_id}: {self.message[:50]}"

class DeviceStatistics(models.Model):
    device = models.OneToOneField(LoRaDevice, on_delete=models.CASCADE, primary_key=True)
    total_messages = models.IntegerField(default=0)
    avg_rssi = models.FloatField(null=True, blank=True)
    avg_snr = models.FloatField(null=True, blank=True)
    last_message_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'device_statistics'

    def __str__(self):
        return f"Stats for {self.device.device_id}"