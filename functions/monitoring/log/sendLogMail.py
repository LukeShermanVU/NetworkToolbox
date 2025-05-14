import datetime
import os
import base64
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

client_secret_path = 'resources/credentials/email/gmail_client_secret.json'
token_path = 'resources/credentials/email/token.json'

def sendLogMail(body):
    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path)

    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                client_secret_path, ['https://www.googleapis.com/auth/gmail.send'])
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open(token_path, 'w') as token:
            token.write(creds.to_json())

    # Build the Gmail API service
    service = build('gmail', 'v1', credentials=creds)

    today_date = datetime.datetime.now().strftime('%Y-%m-%d')

    # Create an email message with recipient, subject, and message body
    message = {
        'raw': base64.urlsafe_b64encode(
            'To: luke.sherman@veteransunited.com\n'
            f'Subject: Firewall Toolbox Log - {today_date}\n'
            '\n'
            f'Log:\n{body}'.encode("utf-8")).decode("utf-8")
    }

    try:
        # Send the email
        message = service.users().messages().send(userId='me', body=message).execute()
        print(f"Log Mail Sent. Message Id: {message['id']}")
    except HttpError as error:
        print(f"An error occurred: {error}")
