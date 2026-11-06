#!/usr/bin/env python
import os
import gspread
import io
import random
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from dotenv import load_dotenv

load_dotenv()  # backend/.env

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
VERIFIED_NUMBER = os.getenv("VERIFIED_NUMBER")


# --- CONFIGURATION ---
SERVICE_ACCOUNT_FILE = os.environ["GOOGLE_SERVICE_ACCOUNT_FILE"]  # path to the key, kept out of git
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets', 
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/chat.bot',
    'https://www.googleapis.com/auth/chat.spaces',
    'https://www.googleapis.com/auth/chat.spaces.create'
]
SHEET_NAME = 'Stage Hub Data' # Name of your Google Sheet
DOWNLOAD_FOLDER = 'Downloads' 

creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)

gc = gspread.authorize(creds)

sh = gc.open(SHEET_NAME)

# Read names from column A and phone numbers from column C.
worksheet = sh.sheet1
rows = worksheet.get_all_values()
names_and_phone_numbers = [
	{
		"name": row[0].strip(),
		"phone_number": row[2].strip(),
	}
	for row in rows[1:]  # Skip the header row.
	if len(row) >= 3 and (row[0].strip() or row[2].strip())
]

print(f"Found {len(names_and_phone_numbers)} names and phone numbers in the Google Sheet.")
print(f"Sample data: {names_and_phone_numbers[:5]}")  # Print the first 5 entries for verification
'''
import os
from twilio.rest import Client

def send_sms(name, phone_number, message):
    """Sends an SMS to the given phone number."""
    # Twilio SMS sending logic
    
    print(f"Sending SMS to {name} at {phone_number}: {message}")

from dotenv import load_dotenv


# Load variables from .env file
load_dotenv()

# Read environment variables
account_sid = os.environ["TWILIO_ACCOUNT_SID"]
auth_token = os.environ["TWILIO_AUTH_TOKEN"]
twilio_number = os.environ["TWILIO_PHONE_NUMBER"]
verified_number = os.environ["VERIFIED_NUMBER"]

# Initialize Twilio client
client = Client(account_sid, auth_token)

# Send the SMS
message = client.messages.create(
    body="Hello! This is a test message from your Twilio Free Trial.",
    from_=twilio_number,
    to=verified_number
)

print("Message sent!")
print("Message SID:", message.sid)
'''

def send_chat_message(space_id, message_text):
    """Sends a message to an existing Google Chat space or DM."""
    chat_service = build('chat', 'v1', credentials=creds)
    
    # Format the space name properly
    space_name = f"spaces/{space_id}"
    
    message = {
        'text': message_text
    }
    
    try:
        # Just create the message in the space, no setup required!
        chat_service.spaces().messages().create(
            parent=space_name,
            body=message
        ).execute()
        
        print(f"  -> DM sent successfully!")
        
    except Exception as e:
        print(f"  -> Failed to send message: {e}")

def generate_phonebook():
    """Loops through all bot spaces, finds the human, and prints their Space ID."""
    chat_service = build('chat', 'v1', credentials=creds)
    
    try:
        # 1. Ask Google for a list of all spaces the bot is in
        spaces = chat_service.spaces().list().execute().get('spaces', [])
        
        if not spaces:
            print("The bot has no chats yet!")
            return

        print("USER_PHONEBOOK = {")
        phonebook = {}
        
        # 2. Check each space one by one
        for space in spaces:
            space_name = space['name']
            
            # 3. Ask Google for a list of members inside this specific space
            memberships = chat_service.spaces().members().list(
                parent=space_name
            ).execute().get('memberships', [])
            
            # 4. Find the human (ignore the bot itself)
            for membership in memberships:
                user = membership.get('member', {})
                if user.get('type') == 'HUMAN':
                    # Google provides their Workspace Display Name (e.g., "Collin Kress")
                    display_name = user.get('displayName', 'Unknown')
                    clean_space_id = space_name.replace('spaces/', '')
                    
                    print(f'    "{display_name}": "{clean_space_id}",')
                    phonebook[display_name] = clean_space_id
                    
        print("}")
        return phonebook
        
    except Exception as e:
        print(f"Failed to generate phonebook: {e}")

# Call it once to harvest your IDs!
phonebook = generate_phonebook()
send_chat_message(phonebook["Collin Kress"], "Test!")