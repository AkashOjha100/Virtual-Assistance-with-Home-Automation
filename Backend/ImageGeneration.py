import asyncio
from random import randint
from PIL import Image 
import requests 
from dotenv import get_key
import os
from time import sleep
import traceback

# Ensure directories exist
os.makedirs("Data", exist_ok=True)
os.makedirs("Frontend/Files", exist_ok=True)

def open_images(prompt):
    folder_path = "Data"
    prompt = prompt.replace(" ", "_")

    Files = [f"{prompt}{i}.jpg" for i in range(1, 5)]

    for jpg_file in Files:
        image_path = os.path.join(folder_path, jpg_file)
        try:
            if os.path.exists(image_path):
                img = Image.open(image_path)
                print(f"Opening image: {image_path}")
                img.show()
                sleep(1)
            else:
                print(f"Image not found: {image_path}")
        except Exception as e:
            print(f"Error opening {image_path}: {str(e)}")

API_URL = "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-xl-base-1.0"
headers = {"Authorization": f"Bearer {get_key('.env', 'HuggingFaceAPIKey')}"}

async def query(payload):
    try:
        response = await asyncio.to_thread(requests.post, API_URL, headers=headers, json=payload)
        response.raise_for_status()  # Raise exception for bad status codes
        return response.content
    except Exception as e:
        print(f"API request failed: {str(e)}")
        return None

async def generate_images(prompt: str):
    tasks = []
    prompt = prompt.strip()  # Clean the prompt

    if not prompt:
        print("Error: Empty prompt received")
        return

    for i in range(4):
        payload = {
            "inputs": f"{prompt}, quality=4k, sharpness=maximum, Ultra High details, high resolution, seed={randint(0,1000000)}",    
        }
        task = asyncio.create_task(query(payload))
        tasks.append(task)

    image_bytes_list = await asyncio.gather(*tasks)

    for i, image_bytes in enumerate(image_bytes_list):
        if image_bytes is not None:
            try:
                filename = f"Data/{prompt.replace(' ','_')}{i + 1}.jpg"
                with open(filename, "wb") as f:
                    f.write(image_bytes)
                print(f"Saved image: {filename}")
            except Exception as e:
                print(f"Error saving image {i+1}: {str(e)}")
        else:
            print(f"Image {i+1} generation failed")

def GenerateImages(prompt: str):
    try:
        asyncio.run(generate_images(prompt))
        open_images(prompt)
    except Exception as e:
        print(f"Error in GenerateImages: {str(e)}")
        traceback.print_exc()

def main():
    while True:
        try:
            data_file = "Frontend/Files/ImageGeneration.data"
            
            if not os.path.exists(data_file):
                sleep(1)
                continue
                
            with open(data_file, "r") as f:
                data = f.read().strip()
            
            if not data:
                sleep(1)
                continue
                
            try:
                Prompt, Status = data.split(",", 1)
            except ValueError:
                print(f"Invalid data format in {data_file}")
                sleep(1)
                continue

            if Status.strip() == "True":
                print(f"Generating Images for prompt: {Prompt}")
                GenerateImages(prompt=Prompt)

                with open(data_file, "w") as f:
                    f.write("False,False")
                break
            
            sleep(1)
        
        except Exception as e:
            print(f"Error in main loop: {str(e)}")
            traceback.print_exc()
            sleep(1)

if __name__ == "__main__":
    main()