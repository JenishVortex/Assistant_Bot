

import customtkinter as ctk
import tkinter as tk
import tkinter.font as tkFont

import threading
import webbrowser
import pyttsx3
import speech_recognition as sr
import pyaudio
import urllib.parse
from datetime import datetime
import google.generativeai as genai
import requests
import pyjokes
import json
# used to check two closely matches between sequence ,string,etc
from difflib import get_close_matches
import os
import subprocess


# for set voice setting
engine = pyttsx3.init('sapi5')
voices = engine.getProperty('voices')
print(voices[0].id)
engine.setProperty('voices', voices[0].id)
engine.setProperty('rate',170)


# text to speech
def speak(audio):
  chat_text.insert("end", f"BOT:{audio.lower()}\n")
  engine.say(audio)
  engine.runAndWait()

#to convert voice to text
def takecommand(max_attempts=1):
    r = sr.Recognizer()
    attempts = 0
    while attempts < max_attempts:
        with sr.Microphone() as source:
            r.pause_threshold = 1
            audio = r.listen(source, timeout=5, phrase_time_limit=8)

        try:
            query = r.recognize_google(audio, language='en-in')
            return query
        except Exception as e:
            attempts += 1
            if attempts < max_attempts:
                speak("say that again sir")

    speak("Failed to recognize voice after multiple attempts.")
    return "none"

#WEATHER REPORT
api_key ="fae6b30e63704d11abb172557243101"
def get_current_weather(city,country_code):
    base_url = "http://api.weatherapi.com/v1/current.json"
    query_params = {
        "key": api_key,
        "q": f"{city},{country_code}",
        "aqi": "no"  # Exclude air quality data to avoid extra API calls
    }

    response = requests.get(f"{base_url}?{urllib.parse.urlencode(query_params)}")

    if response.status_code == 200:
        return response.json()
    else:
        print(f"Error fetching weather data: {response.status_code}")
        return None

def current_weather():
    weather_data = get_current_weather("Kochi", "IN")

    if weather_data:
        current_temp = weather_data["current"]["temp_c"]
        feels_like = weather_data["current"]["feelslike_c"]
        humidity = weather_data["current"]["humidity"]
        rain_info = weather_data["current"]["precip_mm"]  # Check for precipitation

        chat_text.insert("end",f"BOT: Current weather in Kochi, India ({datetime.now().strftime('%H:%M %d/%m/%Y')}):\n")
        chat_text.insert("end",f"  Temperature: {current_temp:.1f}°C ({feels_like:.1f}°C feels like)\n")
        chat_text.insert("end",f"  Humidity: {humidity}%\n")
        if rain_info > 0:
            chat_text.insert("end",f"  Raining lightly ({rain_info:.1f} mm)")
    else:
        chat_text.insert("end","Failed to retrieve weather data.")

#news
def news(speak_news):
    main_url= 'http://newsapi.org/v2/top-headlines?sources=techcrunch&apiKey=12699d63142c416cb7a58e6c33ceee87'
    main_page = requests.get(main_url).json()
    #print(main_page)
    articles = main_page["articles"]
    #print(articles)
    head =[]
    day=["first","second","third","fourth","fifth","sixth","seventh","eighth","ninth","tenth"]
    for ar in articles:
        head.append(ar["title"])
    for i in range(len(day)):
        news_text = f"\ntoday's {day[i]} news is: {head[i]}"

        if speak_news:
            speak(news_text)
        else:
            chat_text.insert("end",f"BOT :{news_text}")


# function that load a json file
def load_database(file_path: str) -> dict:
    try:
        with open(file_path, 'r') as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"query": []}

#  convert data to string and save the data
def save_database(file_path: str, data: dict):
    with open(file_path, 'w') as file:
        json.dump(data, file, indent=2)

# function that find the best matched query from json file
def find_best_match(user_query: str, query: list[str]) -> str | None:
    matches = get_close_matches(user_query, query, n=1, cutoff=0.6)
    return matches[0] if matches else None

# function which return answer for query if available
def get_answer_for_query(question: str, database: dict) -> str | None:
    for q in database["user_reply"]:
        if q["question"] == question:
            return q["answer"]
    return None

#using ai
def genai_in(user_input):
    genai.configure(api_key="AIzaSyCw00sDl4OOJC_UexK8FBX3Dgxwv9l6lTk")
    #model setup
    generation_config = {
    "temperature": 0.9,
     "top_p": 1,
    "top_k": 1,
    "max_output_tokens": 2048,
    }

    safety_settings = [
     {
      "category": "HARM_CATEGORY_HARASSMENT",
     "threshold": "BLOCK_MEDIUM_AND_ABOVE"
    },
    {
      "category": "HARM_CATEGORY_HATE_SPEECH",
      "threshold": "BLOCK_MEDIUM_AND_ABOVE"
    },
     {
        "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
     "threshold": "BLOCK_MEDIUM_AND_ABOVE"
     },
     {
       "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
      "threshold": "BLOCK_MEDIUM_AND_ABOVE"
        },
        ]
    model = genai.GenerativeModel(model_name="gemini-pro",
                              generation_config =generation_config ,
                              safety_settings=safety_settings)
    prompt_new = [user_input]
    response = model.generate_content(prompt_new)
    return response.text

#new answer generate using ai
def ai_text(user_input):
    chat_text.insert("end", 'BOT: wait Let me think?\n')
    new_answer = genai_in(user_input)
    return new_answer

# telling current time
def current_time():
    ct= datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return ct

# ip address
def ip_address():
    response = requests.get("https://api.ipify.org?format=json")
    data = response.json()
    public_ip_address = data["ip"]
    return public_ip_address
#saving json file for interaction
def save_inter(user_input):
    database2=load_database('database2.json')
    database2["interactions"].append({"question":user_input,"datetime": current_time()})
    save_database('database2.json',database2)

# query retrieval or adding to json
def chat_bot(user_input):
    database= load_database('database.json')
    database3=load_database('database3.json')
    answer_got=None
    question_list = [q["question"] for q in database3["user_reply"]]
    best_match = find_best_match(user_input, question_list)
    user_input_token = user_input.strip().lower()
    keywords = {"write ", "answer", "code", "using ai", "define", "definition", "do you know", "mean", "explain"
                    ,"compose", "how to", "elaborate", "similarities", "difference", "solution", "provide", "what are",
                    "what is ","compare", "discuss", "describe", "outline", "create", "about", "discuss", "identify",
                    "details","evaluate", "analyse"}
    if (any(keyword in user_input_token for keyword in keywords ) and "your" not in user_input_token) :
        answer_got=ai_text(user_input)
        new_answer=answer_got
        if new_answer and new_answer.lower() != 'None':
            database["query"].append({"question": user_input, "answer": new_answer,"datetime": current_time()})
            save_database('database.json',database)

    elif "youtube" in user_input_token:
        chat_text.insert("end","BOT:opening youtube\n")
        save_inter("youtube")
        webbrowser.open("https://www.youtube.com/")

    elif "news" in user_input_token:
        save_database('database.json', database)
        news(False)
        save_inter("news")

    elif "ip" in user_input_token and  "address" in user_input_token:
        answer_got=ip_address()
        save_inter("ip_address")

    elif "weather" in user_input_token:
        answer_got=current_weather()
        save_inter("weather")

    elif "open" in user_input_token and  "calculator" in user_input_token:
        chat_text.insert("end", "BOT:opening calculator\n")
        save_inter("calculator")
        subprocess.call("calc.exe")

    elif  "open" in user_input_token and  "notepad" in user_input_token:
        chat_text.insert("end", "BOT:opening notepad\n")
        save_inter("notepad")
        subprocess.call("notepad.exe")

    elif  "open" in user_input_token and  "cmd" in user_input_token:
        chat_text.insert("end", "BOT:opening cmd\n")
        save_inter("cmd")
        subprocess.call("cmd.exe")

    elif  ("open" in user_input_token and  "controlpanel" in user_input_token):
        chat_text.insert("end", "BOT:opening notepad\n")
        save_inter("control panel")
        os.system("start control panel")

    elif "joke" in user_input_token or "jokes" in user_input_token:
        answer_got=pyjokes.get_joke()
        save_inter("joke")

    elif "shutdown"  in user_input_token :
        save_inter("jokes")
        chat_text.insert("end", "BOT: shutting down the computer\n")
        subprocess.call('shutdown / p /f')


    elif "restart" in user_input_token:
        save_inter("restart")
        chat_text.insert("end", "BOT: restarting the computer\n")
        subprocess.call(["shutdown", "/r"])

    elif best_match:
            answer_got = get_answer_for_query(best_match, database3)
    print("returned")
    return answer_got


#gui



# Create the main window with CustomTkinter
app = ctk.CTk()

app.title("Chatbot")
app.geometry("600x700")


#adding theme
ctk.set_default_color_theme("dark-blue")
ctk.set_appearance_mode("dark")




#textbox and scrollableframe
chat_frame = ctk.CTkScrollableFrame(master=app,width=550,height=400)
chat_text = ctk.CTkTextbox(master=chat_frame,width=550,height=400)
chat_text.insert(1.0,text="BOT: how can i help you?\n")
chat_frame.pack(pady=20)
chat_text.pack(padx=10, pady=10)


#adding tabs
tabview=ctk.CTkTabview(master=app,width=550,height=300,anchor="s")
tabview.pack()

tabview.add("OTHER")
tabview.add("TALK")
tabview.add("CHAT")

#adding radiobutton on tab-1
tabview.set("CHAT")

label_command=ctk.CTkLabel(tabview.tab("OTHER"),text="Various Commands and\n Functionalities!",width=100,height=50)
label_command.pack(padx=20,pady=20)

#toplevel

toplevel=None
text_2 = """\n\n\nCOMMANDS:
_________________________________________________
    - youtube :   Opens YouTube in a web browser.
    - news :   Fetches and displays news.
    - ip address :   Retrieves the IP address.
    - weather :   Provides current weather information.
    - open calculator :   Opens the calculator.
    - open notepad :   Opens Notepad.
    - open cmd :   Opens the command prompt (CMD).
    - open control panel :   Opens the Control Panel.
    - joke :   Tells a joke.
    - shutdown :   Shuts down the computer.
    - restart :   Restarts the computer.\n\n\n\n"""
text_3="""QUERIES:
__________________________________________________
    -hi!
    -greetings!
    -thank you!
    -i'm sorry, i don't understand.
    -what's your favorite color?
    -what are you?
    -where are you from?
    -do you have any hobbies?
    -i need some help.
    -can you do [specific task]?
    -how does your day look?
    -is that all you can do?
    -what's the meaning of life?"""
def open_toplevel():
    global toplevel
    if toplevel is None or not toplevel.winfo_exists():
        toplevel = ctk.CTkToplevel(app)
        toplevel.geometry("600x700")
        label_tlw = ctk.CTkLabel(master=toplevel, text=text_2+text_3,justify="left",anchor="n",padx=20,font=ctk.CTkFont(size=15))
        label_tlw.pack( expand=True, fill="both")
    else:
        toplevel.focus()  # if window exists focus it



button_1 = ctk.CTkButton(tabview.tab("OTHER"), text="View", command=open_toplevel)
button_1.pack(side="top", padx=20, pady=20)


#add elements in tab3

label_1=ctk.CTkLabel(tabview.tab("CHAT"),text="Start  a  conversation \n with  our  intelligent\n  chatbot !",width=100,height=50)
label_2=ctk.CTkLabel(tabview.tab("CHAT"),text="Talk and  chat for instant assistance.",width=100,height=20)
label_1.pack(pady=20)
label_2.pack(padx=10,pady=20)




textbox_0=ctk.CTkTextbox(tabview.tab("CHAT"),width=500,height=40)
textbox_0.pack(side="left",anchor="sw",expand=True)


def button_event():
    text = textbox_0.get("1.0", "end-1c")
    chat_text.insert("end", f"YOU: {text}\n")
    textbox_0.delete("0.0", "end")
    threading.Thread(target=process_user_input, args=(text,)).start()

def process_user_input(text):
    result = chat_bot(text)
    if result is not None:
        chat_text.insert("end", f"BOT: {result}\n")



cbutton=ctk.CTkButton(tabview.tab("CHAT"),text="send->", command=button_event,width=10,height=40)
cbutton.pack(side="right",anchor="se")

#adding element in tab 2

#adding radiobutton
def radiobutton_event():
    if  (radio_var.get()==1):
        joke = pyjokes.get_joke()
        chat_text.insert("end",f"YOU:tell me a joke\n")
        save_inter("jokes")
        threading.Thread(target=speak, args=(joke,)).start()


    elif (radio_var.get()==2):
        chat_text.insert("end","YOU:play some music in youtube\nBOT:opening youtube\n")
        save_inter("music")
        webbrowser.open("https://www.youtube.com/results?search_query=music")
    elif (radio_var.get() == 3):
        chat_text.insert("end","YOU:wanna know about today's weather\n")
        save_inter("weather report")
        threading.Thread(target=current_weather(),).start()

    elif(radio_var.get()==4):
        save_inter("news")
        threading.Thread(target=news, args=(False,)).start()





radio_var = tk.IntVar(value=0)
rbutton1 = ctk.CTkRadioButton(tabview.tab("TALK"), text="         TELL ME A JOKE      ", command=radiobutton_event, variable= radio_var, value=1)
rbutton2=ctk.CTkRadioButton(tabview.tab("TALK"), text="      PLAY SOME MUSIC IN YOUTUBE   ",command=radiobutton_event, variable= radio_var, value=2)
rbutton3 = ctk.CTkRadioButton(tabview.tab("TALK"),text="  WANNA KNOW ABOUT TODAY'S WEATHER      ", command=radiobutton_event, variable= radio_var, value=3)
rbutton4=ctk.CTkRadioButton(tabview.tab("TALK"), text="     LET READ SOME NEWS REPORT   ",command=radiobutton_event, variable= radio_var, value=4)


rbutton1.pack(anchor="e",padx=20,pady=10)
rbutton2.pack(anchor="e",padx=20,pady=10)
rbutton3.pack(anchor="e",padx=20,pady=10)
rbutton4.pack(anchor="e",padx=20,pady=10)

#calls when send  activated button is clicked
bool =True
def button_event():
    chat_text.insert("end", "BOT: I am listening\n")
    listening_thread=threading.Thread(target=listen_and_process)
    listening_thread.start()

       # listening_thread.join()

#inserts answers as per audio query
def listen_and_process():
    text = takecommand()
    chat_text.insert("end", f"YOU: {text}\n")
    threading.Thread(target=process_user_input, args=(text,)).start()


button_a =ctk.CTkButton(tabview.tab("TALK"),text="ACTIVATE", command=button_event,width=10,height=40)
button_a.pack()

if __name__ =="__main__":
    app.mainloop()