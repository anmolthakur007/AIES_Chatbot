# api_wrapper.py

from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import random
import json
import pickle
import numpy as np
from keras.models import load_model # Renamed import for clarity below
import nltk
from nltk.stem import WordNetLemmatizer
from fastapi.middleware.cors import CORSMiddleware
import os 
# Ensure NLTK data is available if missing
# In api_wrapper.py (around line 18)



# --- 1. INITIALIZATION: LOAD RESOURCES ONCE ---
app = FastAPI(title="Chatbot Neural Network API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins (good for development)
    allow_credentials=True,
    allow_methods=["*"],  # Allows POST, GET, OPTIONS, etc.
    allow_headers=["*"],
)

lemmatizer = WordNetLemmatizer()
intents = {}
words = []
classes = []
model = None

try:
    # Check for files before loading
    if not all(os.path.exists(f) for f in ['intents.json', 'words.pkl', 'classes.pkl', 'chatbot_model.h5']):
        raise FileNotFoundError("One or more required model files are missing.")
        
    intents = json.loads(open('intents.json').read()) 
    words = pickle.load(open('words.pkl', 'rb'))
    classes = pickle.load(open('classes.pkl', 'rb'))
    model = load_model('chatbot_model.h5')
    
    print("✅ Chatbot engine loaded successfully.")
    MODEL_STATUS = "READY"
except Exception as e:
    print(f"❌ ERROR loading model resources: {e}")
    MODEL_STATUS = "ERROR"

# --- 2. THE CORE CHATBOT FUNCTIONS (Copied from chatbot.py) ---

def clean_up_sentence(sentence):
    sentence_words = nltk.word_tokenize(sentence)
    sentence_words = [lemmatizer.lemmatize(word) for word in sentence_words]
    return sentence_words

def bag_of_words (sentence):
    sentence_words = clean_up_sentence(sentence)
    bag = [0] * len(words)
    for w in sentence_words:
        for i, word in enumerate(words):
            if word == w:
                bag[i] = 1
    return np.array(bag)

def predict_class (sentence):
    # Model prediction includes the array wrapping for the input
    bow = bag_of_words (sentence)
    res = model.predict(np.array([bow]))[0]
    
    # NOTE: Using your original ERROR_THRESHOLD
    ERROR_THRESHOLD = 0.25 
    results = [[i, r] for i, r in enumerate(res) if r > ERROR_THRESHOLD]

    results.sort(key=lambda x: x[1], reverse=True)
    return_list = []
    for r in results:
        # NOTE: Probability is now a float, not a string, for better data hygiene
        return_list.append({'intent': classes[r[0]], 'probability': float(r[1])}) 
    return return_list

def get_response_text(intents_list):
    """Retrieves the random text response from the intents.json file."""
    if not intents_list:
        return "I'm sorry, I don't understand that. Can you rephrase?"

    tag = intents_list[0]['intent']
    list_of_intents = intents['intents']
    for i in list_of_intents:
        if i['tag'] == tag:
            return random.choice(i['responses'])
    return "Error: Response tag not found."


# --- 3. API CONTRACT DEFINITION (The GUI's Blueprint) ---

class PredictedIntent(BaseModel):
    """Structure for the model's raw output."""
    intent: str
    probability: float

class ChatRequest(BaseModel):
    """The data your GUI sends to the API."""
    message: str

class ChatResponse(BaseModel):
    """The complete structured data your GUI receives."""
    reply_text: str # The final, chosen text response
    status: str # "success", "no_match", or "error"
    top_intents: List[PredictedIntent] # The model's raw predictions (crucial data)
    session_id: Optional[str] = None

# --- 4. API ENDPOINTS ---

@app.post("/chat", response_model=ChatResponse)
def handle_chat_message(request: ChatRequest):
    """Main endpoint to get a chatbot response."""
    if MODEL_STATUS != "READY":
        return ChatResponse(reply_text="Bot engine is offline.", status="error", top_intents=[])

    user_message = request.message
    
    # 1. Get prediction list from model
    prediction_list = predict_class(user_message)

    if not prediction_list:
        return ChatResponse(
            reply_text="I'm sorry, I don't understand. Can you rephrase?",
            status="no_match",
            top_intents=[]
        )

    # 2. Get the final response text
    final_text = get_response_text(prediction_list)

    return ChatResponse(
        reply_text=final_text,
        status="success",
        top_intents=prediction_list
    )

@app.get("/status")
def get_health_status():
    """Health check for the API."""
    return {"model_status": MODEL_STATUS, "api_version": "1.0"}


if __name__ == "__main__":
    # Start the server (for development, use the reload flag)
    uvicorn.run("api_wrapper:app", host="0.0.0.0", port=8000, reload=True)