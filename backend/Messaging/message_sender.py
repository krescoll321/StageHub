#!/usr/bin/env python
"""Google Sheets contact loader and Google Chat helper for StageHub messaging."""
import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/chat.bot",
    "https://www.googleapis.com/auth/chat.spaces",
    "https://www.googleapis.com/auth/chat.spaces.create",
]
DEFAULT_SHEET_NAME = "Stage Hub Data"


def _get_credentials():
    service_account_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
    if not service_account_file:
        raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_FILE is not configured.")

    from google.oauth2.service_account import Credentials

    return Credentials.from_service_account_file(service_account_file, scopes=SCOPES)


def load_sheet_contacts(
    sheet_name: str = DEFAULT_SHEET_NAME,
    creds=None,
) -> list[dict[str, str]]:
    """Read performer names (column A) and phone numbers (column C) from Google Sheets."""
    credentials = creds or _get_credentials()
    import gspread

    gc = gspread.authorize(credentials)
    worksheet = gc.open(sheet_name).sheet1
    rows = worksheet.get_all_values()
    return [
        {
            "name": row[0].strip(),
            "phone_number": row[2].strip(),
        }
        for row in rows[1:]
        if len(row) >= 3 and (row[0].strip() or row[2].strip())
    ]


def send_chat_message(space_id: str, message_text: str, creds=None) -> bool:
    """Send a text message to an existing Google Chat space or DM."""
    credentials = creds or _get_credentials()
    from googleapiclient.discovery import build

    chat_service = build("chat", "v1", credentials=credentials)
    space_name = space_id if space_id.startswith("spaces/") else f"spaces/{space_id}"

    try:
        chat_service.spaces().messages().create(
            parent=space_name,
            body={"text": message_text},
        ).execute()
        print("  -> DM sent successfully!")
        return True
    except Exception as exc:
        print(f"  -> Failed to send message: {exc}")
        return False


def generate_phonebook(creds=None) -> dict[str, str]:
    """List bot spaces and map each human member's display name to their space ID."""
    credentials = creds or _get_credentials()
    from googleapiclient.discovery import build

    chat_service = build("chat", "v1", credentials=credentials)

    try:
        spaces = chat_service.spaces().list().execute().get("spaces", [])
        if not spaces:
            print("The bot has no chats yet!")
            return {}

        print("USER_PHONEBOOK = {")
        phonebook: dict[str, str] = {}

        for space in spaces:
            space_name = space["name"]
            memberships = (
                chat_service.spaces()
                .members()
                .list(parent=space_name)
                .execute()
                .get("memberships", [])
            )
            for membership in memberships:
                user = membership.get("member", {})
                if user.get("type") == "HUMAN":
                    display_name = user.get("displayName", "Unknown")
                    clean_space_id = space_name.replace("spaces/", "")
                    print(f'    "{display_name}": "{clean_space_id}",')
                    phonebook[display_name] = clean_space_id

        print("}")
        return phonebook
    except Exception as exc:
        print(f"Failed to generate phonebook: {exc}")
        return {}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inspect Google Sheets contacts and Google Chat spaces."
    )
    parser.add_argument(
        "--sheet",
        default=DEFAULT_SHEET_NAME,
        help=f"Google Sheet name to load (default: {DEFAULT_SHEET_NAME!r}).",
    )
    parser.add_argument(
        "--test-recipient",
        help="Optional display name in the Chat phonebook to send a test DM to.",
    )
    parser.add_argument(
        "--test-message",
        default="Test!",
        help="Message text when --test-recipient is given (default: 'Test!').",
    )
    args = parser.parse_args()

    creds = _get_credentials()
    contacts = load_sheet_contacts(sheet_name=args.sheet, creds=creds)
    print(f"Found {len(contacts)} names and phone numbers in the Google Sheet.")
    print(f"Sample data: {contacts[:5]}")

    phonebook = generate_phonebook(creds=creds)
    if args.test_recipient:
        space_id = phonebook.get(args.test_recipient)
        if not space_id:
            raise SystemExit(
                f"Recipient {args.test_recipient!r} not found in Google Chat phonebook."
            )
        send_chat_message(space_id, args.test_message, creds=creds)


if __name__ == "__main__":
    main()
