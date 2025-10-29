from googlesearch import search
from groq import Groq
from json import load, dump
import datetime
from dotenv import dotenv_values
import os
import requests
from bs4 import BeautifulSoup

# Load environment variables
env_vars = dotenv_values(".env")

Username = env_vars.get("Username")
Assistantname = env_vars.get("Assistantname")
GroqAPIKey = env_vars.get("GroqAPIKey")

client = Groq(api_key=GroqAPIKey) if GroqAPIKey else None

System = f"""Hello, I am {Username}, You are a very accurate and advanced AI chatbot named {Assistantname} which has real-time up-to-date information from the internet.
*** Provide Answers In a Professional Way, make sure to add full stops, commas, question marks, and use proper grammar.***
*** Just answer the question from the provided data in a professional way. ***"""

# Ensure data folder exists
data_path = os.path.join("Data", "ChatLog.json")
if not os.path.exists("Data"):
    os.makedirs("Data")

# Load chat history
try:
    with open(data_path, "r") as f:
        messages = load(f)
except:
    messages = []
    with open(data_path, "w") as f:
        dump(messages, f)

def GoogleSearch(query):
    """Improved Google search with error handling"""
    try:
        results = list(search(query, num_results=5, advanced=False))
        Answer = f"Search results for '{query}':\n"
        
        for i, url in enumerate(results[:5], 1):
            try:
                # Fetch page and extract title/description
                headers = {'User-Agent': 'Mozilla/5.0'}
                page = requests.get(url, headers=headers, timeout=5)
                soup = BeautifulSoup(page.text, 'html.parser')
                
                title = soup.title.string if soup.title else "No title"
                description = ""
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                if meta_desc:
                    description = meta_desc.get('content', "")[:150] + "..."
                
                Answer += f"{i}. {title}\n   {description}\n   {url}\n\n"
            except Exception as e:
                Answer += f"{i}. {url}\n   [Could not fetch details: {str(e)}]\n\n"
        
        return Answer
    except Exception as e:
        return f"Google search failed: {str(e)}"

def AnswerModifier(Answer):
    """Clean answer text"""
    return "\n".join([line for line in Answer.split("\n") if line.strip()])

def Information():
    """Get real-time system information"""
    current_date_time = datetime.datetime.now()
    return f"""Use This Real-time Information if needed:
Day: {current_date_time.strftime("%A")}
Date: {current_date_time.strftime("%d")}
Month: {current_date_time.strftime("%B")}
Year: {current_date_time.strftime("%Y")}
Time: {current_date_time.strftime("%H")} hours, {current_date_time.strftime("%M")} minutes, {current_date_time.strftime("%S")} seconds.
"""

def RealtimeSearchEngine(prompt):
    global messages

    if not client:
        return "Error: Groq API client not configured"

    try:
        # Reload chat history
        with open(data_path, "r") as f:
            messages = load(f)

        # Prepare system messages
        SystemChatBot = [
            {"role": "system", "content": System},
            {"role": "system", "content": Information()}
        ]

        # Only add Google search for non-trivial queries
        if len(prompt.split()) > 2 and not any(word in prompt.lower() for word in ["time", "date", "day"]):
            SystemChatBot.insert(1, {"role": "system", "content": GoogleSearch(prompt)})

        # Append user prompt
        messages.append({"role": "user", "content": prompt})

        # Call Groq AI model
        completion = client.chat.completions.create(
            model="llama3-70b-8192",
            messages=SystemChatBot + messages,
            temperature=0.7,
            max_tokens=2048,
            top_p=1,
            stream=True,
            stop=None
        )

        # Collect response
        Answer = ""
        for chunk in completion:
            if chunk.choices[0].delta.content:
                Answer += chunk.choices[0].delta.content

        Answer = Answer.strip().replace("</s>", "")

        # Save conversation
        messages = [{"role": "user", "content": prompt}, {"role": "assistant", "content": Answer}]
        with open(data_path, "w") as f:
            dump(messages, f, indent=4)

        return AnswerModifier(Answer)

    except Exception as e:
        error_msg = f"Search failed: {str(e)}"
        print(error_msg)
        return error_msg

if __name__ == "__main__":
    while True:
        try:
            prompt = input("Enter your query: ")
            if prompt.lower() in ["exit", "quit"]:
                break
            print(RealtimeSearchEngine(prompt))
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {str(e)}")