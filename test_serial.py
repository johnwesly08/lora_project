import serial
import time
import random

# This simulates a LoRa receiver output
def simulate_lora_receiver():
    devices = ["LORA_TX_01", "LORA_TX_02", "LORA_TX_03"]
    messages = [
        "Hello from device",
        "Temperature: 23.5C",
        "Humidity: 45%",
        "Battery: 85%",
        "Door opened",
        "Motion detected"
    ]
    
    while True:
        device = random.choice(devices)
        message = random.choice(messages)
        rssi = random.randint(-100, -30)
        snr = round(random.uniform(5.0, 15.0), 1)
        
        # Format: TX_DEVICE:RSSI:SNR:MESSAGE
        output = f"TX_DEVICE:{device}:{rssi}:{snr}:{message} #{random.randint(1, 100)}"
        print(output)
        
        time.sleep(5)  # Send every 5 seconds

if __name__ == "__main__":
    simulate_lora_receiver()