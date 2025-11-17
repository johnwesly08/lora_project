from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Count, Avg
from datetime import timedelta
from django.utils import timezone
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

from .models import LoRaDevice, LoRaMessage, DeviceStatistics
from .serializers import LoRaDeviceSerializer, LoRaMessageSerializer, DeviceStatisticsSerializer

@api_view(['GET'])
def device_list(request):
    """Get all LoRa devices"""
    devices = LoRaDevice.objects.all()
    serializer = LoRaDeviceSerializer(devices, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def device_detail(request, device_id):
    """Get specific device details"""
    try:
        device = LoRaDevice.objects.get(device_id=device_id)
        serializer = LoRaDeviceSerializer(device)
        return Response(serializer.data)
    except LoRaDevice.DoesNotExist:
        return Response({'error': 'Device not found'}, status=404)

@api_view(['GET'])
def message_list(request):
    """Get recent LoRa messages with optional filtering"""
    device_id = request.GET.get('device_id')
    limit = int(request.GET.get('limit', 50))
    
    messages = LoRaMessage.objects.all().select_related('device')
    
    if device_id:
        messages = messages.filter(device__device_id=device_id)
    
    messages = messages.order_by('-timestamp')[:limit]
    serializer = LoRaMessageSerializer(messages, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def statistics(request):
    """Get overall statistics"""
    total_messages = LoRaMessage.objects.count()
    unique_devices = LoRaDevice.objects.count()
    active_devices = LoRaDevice.objects.filter(is_active=True).count()
    
    # Recent activity (last hour)
    one_hour_ago = timezone.now() - timedelta(hours=1)
    recent_messages = LoRaMessage.objects.filter(timestamp__gte=one_hour_ago).count()
    
    # Device statistics
    device_stats = DeviceStatistics.objects.all().select_related('device')
    stats_serializer = DeviceStatisticsSerializer(device_stats, many=True)
    
    # Signal quality averages
    avg_rssi = LoRaMessage.objects.filter(rssi__isnull=False).aggregate(Avg('rssi'))['rssi__avg']
    avg_snr = LoRaMessage.objects.filter(snr__isnull=False).aggregate(Avg('snr'))['snr__avg']
    
    return Response({
        'total_messages': total_messages,
        'unique_devices': unique_devices,
        'active_devices': active_devices,
        'recent_messages_last_hour': recent_messages,
        'avg_rssi': avg_rssi,
        'avg_snr': avg_snr,
        'device_statistics': stats_serializer.data
    })

@api_view(['POST'])
def receive_message(request):
    """Receive a message from LoRa device (for testing)"""
    from .serial_reader import save_lora_message
    
    device_id = request.data.get('device_id')
    message = request.data.get('message')
    rssi = request.data.get('rssi')
    snr = request.data.get('snr')
    
    if not device_id or not message:
        return Response(
            {'error': 'device_id and message are required'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Save message using our serial reader logic
    message_data = {
        'device_id': device_id,
        'message': message,
        'rssi': rssi,
        'snr': snr,
        'packet_size': len(message)
    }
    
    lora_message = save_lora_message(message_data)
    
    # Broadcast via WebSocket
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        "lora_messages",
        {
            "type": "lora_message",
            "message": {
                'device_id': device_id,
                'message': message,
                'rssi': rssi,
                'snr': snr,
                'packet_size': len(message),
                'timestamp': lora_message.timestamp.isoformat()
            }
        }
    )
    
    serializer = LoRaMessageSerializer(lora_message)
    return Response(serializer.data, status=status.HTTP_201_CREATED)

@api_view(['POST'])
def hub_message_received(request):
    """Receive communication logs from the Hub ESP32"""
    from .serial_reader import save_lora_message
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    
    data = request.data
    
    # Expected JSON format from Hub:
    # {
    #   "message_id": "123",
    #   "from_node": "NODE_A",
    #   "to_node": "NODE_B", 
    #   "message": "Hello World",
    #   "ack_received": true,
    #   "rssi": -45,
    #   "snr": 9.5
    # }
    
    # Create message text that shows the communication flow
    message_text = f"To {data['to_node']}: {data['message']}"
    if data.get('ack_received'):
        message_text += " ✅ (ACK Received)"
    
    # Save to database using existing function
    message_data = {
        'device_id': data['from_node'],
        'message': message_text,
        'rssi': data.get('rssi'),
        'snr': data.get('snr'),
        'packet_size': len(data['message'])
    }
    
    lora_message = save_lora_message(message_data)
    
    # Broadcast to WebSocket for real-time update
    try:
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            "lora_messages",
            {
                "type": "lora_message",
                "message": {
                    'device_id': data['from_node'],
                    'message': message_text,
                    'rssi': data.get('rssi'),
                    'snr': data.get('snr'),
                    'packet_size': len(data['message']),
                    'timestamp': lora_message.timestamp.isoformat() if lora_message else timezone.now().isoformat()
                }
            }
        )
    except Exception as e:
        print(f"WebSocket broadcast failed: {e}")
        # Continue anyway - API will still work
    
    return Response({
        "status": "success", 
        "message": "Communication logged successfully",
        "message_id": data.get('message_id', 'unknown')
    })

@api_view(['GET'])
def health_check(request):
    """Health check endpoint"""
    from .serial_reader import serial_reader
    
    return Response({
        "status": "healthy",
        "serial_connected": serial_reader.is_reading if serial_reader else False,
        "total_devices": LoRaDevice.objects.count(),
        "total_messages": LoRaMessage.objects.count(),
        "timestamp": timezone.now().isoformat()
    })