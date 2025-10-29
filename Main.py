from Backend.Model import FirstLayerDMM
from Backend.RealtimeSearchEngine import RealtimeSearchEngine
from Backend.Automation import Automation
from Backend.SpeechToText import SpeechRecognition
from Backend.Chatboat import ChatBot
from Backend.TextToSpeech import TextToSpeech
from Backend.ImageGeneration import GenerateImages
from Frontend.GUI import (
    SetMicrophoneStatus,    
    ShowTextToScreen,
    SetAssistantStatus,
    GetMicrophoneStatus,
    GetAssistantStatus
)
from Backend.ArduinoIntegration import ArduinoController
from dotenv import dotenv_values
from asyncio import run
from time import sleep 
import subprocess
import threading
import json
import os
import time

# Load environment variables
env_vars = dotenv_values(".env")
Username = env_vars.get("Username", "User")
Assistantname = env_vars.get("Assistantname", "Assistant")
DefaultMessage = f'''{Username}: Hello {Assistantname}, How are you?
{Assistantname}: Welcome {Username}. I am doing well. How may I help you?'''

arduino = ArduinoController()
time.sleep(3)

def HandleCommand(response):
    if any(word in response.lower() for word in ["turn on light", "light on"]):
        arduino.send_command("TURN_ON_LIGHT")
        TextToSpeech().speak("Turning on the light")
    elif any(word in response.lower() for word in ["turn off light", "light off"]):
        arduino.send_command("TURN_OFF_LIGHT")
        TextToSpeech().speak("Turning off the light")
    elif any(word in response.lower() for word in ["turn on fan", "fan on"]):
        arduino.send_command("TURN_ON_FAN")
        TextToSpeech().speak("Turning on the fan")
    elif any(word in response.lower() for word in ["turn off fan", "fan off"]):
        arduino.send_command("TURN_OFF_FAN")
        TextToSpeech().speak("Turning off the fan")

#Check All Sensors...
def check_sensors():
    try:
        if arduino.ser and arduino.ser.in_waiting:
            data = arduino.read_feedback()
            if data:
                if "MOTION_DETECTED" in data:
                    TextToSpeech("Motion detected!")
                    with open(os.path.join("Frontend", "Files", "Responses.data"), "a", encoding='utf-8') as f:
                        f.write(f"\n{Assistantname}: Motion detected!")
                elif "DISTANCE_ALERT" in data:
                    distance = data.split(":")[1]
                    TextToSpeech(f"Warning! Object detected at {distance} centimeters")
                    with open(os.path.join("Frontend", "Files", "Responses.data"), "a", encoding='utf-8') as f:
                        f.write(f"\n{Assistantname}: Object detected at {distance} cm")
                elif "LIGHT_ON" in data:
                    with open(os.path.join("Frontend", "Files", "Responses.data"), "a", encoding='utf-8') as f:
                        f.write(f"\n{Assistantname}: Light turned on")
                elif "LIGHT_OFF" in data:
                    with open(os.path.join("Frontend", "Files", "Responses.data"), "a", encoding='utf-8') as f:
                        f.write(f"\n{Assistantname}: Light turned off")
                elif "FAN_ON" in data:
                    with open(os.path.join("Frontend", "Files", "Responses.data"), "a", encoding='utf-8') as f:
                        f.write(f"\n{Assistantname}: Fan turned on")
                elif "FAN_OFF" in data:
                    with open(os.path.join("Frontend", "Files", "Responses.data"), "a", encoding='utf-8') as f:
                        f.write(f"\n{Assistantname}: Fan turned off")
    except Exception as e:
        print(f"Sensor check error: {e}")

def ShowDefaultChatIfNoChats():
    chatlog_path = os.path.join("Data", "ChatLog.json")
    if os.path.exists(chatlog_path):
        with open(chatlog_path, "r", encoding='utf-8') as file:
            if len(file.read()) < 5:
                with open(os.path.join("Frontend", "Files", "Database.data"), 'w', encoding='utf-8') as f:
                    f.write("")
                with open(os.path.join("Frontend", "Files", "Responses.data"), 'w', encoding='utf-8') as f:
                    f.write(DefaultMessage)
    else:
        with open(chatlog_path, 'w', encoding='utf-8') as f:
            json.dump([], f)

def ReadChatLogjson():
    with open(os.path.join("Data", "ChatLog.json"), 'r', encoding='utf-8') as file:
        return json.load(file)

def ChatLogIntegration():
    json_data = ReadChatLogjson()
    formatted_chatlog = ""
    for entry in json_data:
        if entry["role"] == "user":
            formatted_chatlog += f"{Username}: {entry['content']}\n"
        elif entry["role"] == "assistant":
            formatted_chatlog += f"{Assistantname}: {entry['content']}\n"

    with open(os.path.join("Frontend", "Files", "Database.data"), 'w', encoding='utf-8') as file:
        file.write(formatted_chatlog)

def ShowChatsOnGUI():
    db_path = os.path.join("Frontend", "Files", "Database.data")
    if os.path.exists(db_path):
        with open(db_path, "r", encoding='utf-8') as file:
            data = file.read()
            if data:
                with open(os.path.join("Frontend", "Files", "Responses.data"), "w", encoding='utf-8') as f:
                    f.write(data)

def InitialExecution():
    # Initialize status files
    SetMicrophoneStatus("False")
    ShowTextToScreen("")
    SetAssistantStatus("Ready")
    
    ShowDefaultChatIfNoChats()
    ChatLogIntegration()
    ShowChatsOnGUI()

InitialExecution()


def MainExecution():
    TaskExecution = False
    ImageExecution = False
    ImageGenerationQuery = ""

    # Get user query first
    SetAssistantStatus("Listening...")
    query = SpeechRecognition()
    if not query:
        return False
        
    ShowTextToScreen(f"{Username}: {query}")
    SetAssistantStatus("Thinking...")

    # Check for Arduino commands first
    HandleCommand(query)

    # Process other commands
    Decision = FirstLayerDMM(query)
    print(f"\nDecision: {Decision}\n")

    G = any([i for i in Decision if i.startswith("general")])
    R = any([i for i in Decision if i.startswith("realtime")])

    Merged_query = " and ".join(
        [" ".join(i.split()[1:]) for i in Decision if i.startswith("general") or i.startswith("realtime")]
    )

    for queries in Decision:
        if "generate " in queries:
            ImageGenerationQuery = str(queries)
            ImageExecution = True
            clean_query = ImageGenerationQuery.replace("generate image ", "").strip()
            GenerateImages(clean_query)
            image_files = [f for f in os.listdir("Data") 
                            if f.startswith(clean_query.replace(" ", "_")) and f.endswith(".jpg")]
            if image_files:
                answer = f"I've generated {len(image_files)} images based on your request."
                ShowTextToScreen(f"{Assistantname}: {answer}")
                TextToSpeech(answer)

    for queries in Decision:
        if not TaskExecution:
            if any(queries.startswith(func) for func in ["open", "close", "play", "system", "content", "google search", "youtube search"]):
                run(Automation(list(Decision)))
                TaskExecution = True

    if ImageExecution:
        with open(os.path.join("Frontend", "Files", "ImageGeneration.data"), "w") as file:
            file.write(f"{ImageGenerationQuery},True")

        try:
            subprocess.Popen(['python', os.path.join("Backend", "ImageGeneration.py")],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            stdin=subprocess.PIPE, shell=False)
        except Exception as e:
            print(f"Error starting ImageGeneration.py: {e}")

    if G and R:
        SetAssistantStatus("Searching...")
        Answer = RealtimeSearchEngine(Merged_query)
        ShowTextToScreen(f"{Assistantname}: {Answer}")
        SetAssistantStatus("Answering...")
        TextToSpeech(Answer)
        return True
    else:
        for Queries in Decision:
            if "general" in Queries:
                SetAssistantStatus("Thinking...")
                QueryFinal = Queries.replace("general ", "")
                Answer = ChatBot(QueryFinal)
                ShowTextToScreen(f"{Assistantname}: {Answer}")
                SetAssistantStatus("Answering...")
                TextToSpeech(Answer)
                return True
            
            elif "realtime" in Queries:
                SetAssistantStatus("Searching...")
                QueryFinal = Queries.replace("realtime ", "")
                Answer = RealtimeSearchEngine(QueryFinal)
                ShowTextToScreen(f"{Assistantname}: {Answer}")
                TextToSpeech(Answer)
                return True
            
            elif "exit" in Queries:
                QueryFinal = "Okay, Bye!"
                Answer = ChatBot(QueryFinal)
                ShowTextToScreen(f"{Assistantname}: {Answer}")
                SetAssistantStatus("Answering...")
                TextToSpeech(Answer)
                os._exit(1)
    return False

def FirstThread():
    while True:
        check_sensors()
        if GetMicrophoneStatus():
            try:
                MainExecution()
            except Exception as e:
                print(f"Error in MainExecution: {str(e)}")
                SetAssistantStatus("Error Occurred")
        else:
            if "Available..." not in GetAssistantStatus():
                SetAssistantStatus("Available...")
        sleep(0.1)

def SecondThread():
    from Frontend.GUI import GraphicalUserInterFace
    GraphicalUserInterFace()

if __name__ == "__main__":
    thread2 = threading.Thread(target=FirstThread, daemon=True)
    thread2.start()
    SecondThread()