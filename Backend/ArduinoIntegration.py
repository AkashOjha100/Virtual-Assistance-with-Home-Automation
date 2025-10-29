import serial
import time

class ArduinoController:
    def __init__(self, port='COM7', baudrate=9600):
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
            time.sleep(2)  # Let Arduino reset
            print("✅ Arduino connected successfully.")
        except Exception as e:
            print(f"❌ Error connecting to Arduino: {e}")
            self.ser = None

    
    def send_command(self, command):
        if self.ser:
            try:
                self.ser.write((command + '\n').encode())
                print(f"📤 Sent to Arduino: {command}")
                # Wait for and read Arduino's response
                time.sleep(0.5)  # Give Arduino time to process
                feedback = self.read_feedback()
                if feedback:
                    print(f"🔄 Arduino feedback: {feedback}")
                    return feedback
            except Exception as e:
                print(f"❌ Error sending command: {e}")
        return None

    def read_feedback(self):
        if self.ser and self.ser.in_waiting:
            try:
                data = self.ser.readline().decode().strip()
                if data:
                    print(f"📥 Arduino says: {data}")
                return data
            except Exception as e:
                print(f"❌ Error reading from Arduino: {e}")
                return None
        return None