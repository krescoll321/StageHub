#!/usr/bin/env python
import os
import gspread
import io
import random
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

# --- CONFIGURATION ---
SERVICE_ACCOUNT_FILE = r"C:\Users\colli\Desktop\CS Capstone Project\StageHub\stage-hub-509312-212a42c1e7f6.json"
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

worksheet = sh.sheet1

