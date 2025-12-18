# new main.py
import os
from dotenv import load_dotenv
from flask import Flask, request
from twilio.rest import Client
from twilio.twiml.messaging_response import MessagingResponse
from backend import chatbot
from langchain_core.messages import HumanMessage

# Load environment variables from .env file
load_dotenv()

# --- Twilio Setup ---
# Load credentials from .env
ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")

# Initialize Twilio Client (used for sending messages)
client = Client(ACCOUNT_SID, AUTH_TOKEN)

# --- Flask Setup ---
app = Flask(__name__)

# Helper to define the LangGraph thread ID (using the user's phone number)
def get_config_for_user(user_id: str) -> dict:
    """Creates a unique LangGraph thread_id for each WhatsApp user."""
    # Twilio sends numbers prefixed with 'whatsapp:+...'
    clean_id = user_id.replace("whatsapp:", "")
    return {'configurable': {'thread_id': f'wa-{clean_id}'}}

# Helper function to send the response back via the Twilio API
def send_whatsapp_response(to_number: str, message_content: str):
    """Sends a message back to the user via the Twilio API."""
    try:
        # Note: We use the client to send, not TwiML for complex LangGraph replies
        client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            body=message_content,
            to=to_number
        )
        print(f"✅ Sent response to {to_number}")
    except Exception as e:
        print(f"❌ Error sending message to {to_number}: {e}")

@app.route('/whatsapp', methods=['POST'])
def webhook_handler():
    """
    Twilio calls this endpoint whenever a message is received.
    It acts as the new 'main.py' logic.
    """
    # 1. Parse incoming message data from Twilio's POST request
    sender_number = request.form.get('From')  # e.g., 'whatsapp:+919999999999'
    incoming_message = request.form.get('Body')
    
    if not incoming_message or not sender_number:
        return 'Missing data', 400

    print(f"Received: {incoming_message} from {sender_number}")

    # 2. Invoke the LangGraph chatbot
    try:
        config = get_config_for_user(sender_number)
        
        response = chatbot.invoke(
            {'messages': [HumanMessage(content=incoming_message)]}, 
            config=config
        )
        
        # 3. Extract the AI's final response from the LangGraph output
        ai_message = response['messages'][-1].content
        
    except Exception as e:
        # Catch any errors in the LangGraph logic
        print(f"⚠️ LangGraph Error: {e}")
        ai_message = "I am sorry, an internal error occurred while processing your request. Please try again."

    # 4. Send the response back to WhatsApp
    send_whatsapp_response(sender_number, ai_message)
    print(ai_message)
    # Twilio expects a quick TwiML response, but since we sent the message
    # using the REST API (send_whatsapp_response), we just send an empty TwiML.
    return str(MessagingResponse()), 200

if __name__ == '__main__':
    print("Starting Flask server on http://127.0.0.1:5000...")
    app.run(port=5000, debug=True)





