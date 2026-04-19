import re
import os.path
import logging
from dateutil.relativedelta import relativedelta
from pandas import Series, DataFrame
from pprint import pprint
from datetime import datetime
from dataclasses import dataclass, field
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


def retrieve_messages(creds=None):
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first
    # time.
    if os.path.exists("secrets/token.json"):
        creds = Credentials.from_authorized_user_file("secrets/token.json", SCOPES)
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "secrets/credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    try:
        # Call the Gmail API
        service = build("gmail", "v1", credentials=creds)
        results = (
            service.users()
            .messages()
            .list(userId="me", labelIds=["INBOX"], maxResults=1000)
            .execute()
        )
        messages = results.get("messages", [])

        if not messages:
            print("No messages found.")
            return

        transactions_list = []
        cnt = 0
        for message in messages:
            msg = (
                service.users().messages().get(userId="me", id=message["id"]).execute()
            )
            date = [
                i["value"] for i in msg["payload"]["headers"] if i["name"] == "Date"
            ][0]
            subject = [
                i["value"] for i in msg["payload"]["headers"] if i["name"] == "Subject"
            ][0]

            if "Transaction Alert" in subject:
                try:
                    # Sat, 4 Oct 2025 22:55:26 -400
                    snippet = "".join(list(msg["snippet"]))
                    # value, currency = re.search(r'\$([\d,.]+)\s+([A-Z]{3})', snippet).groups()
                    value, currency, vendor = re.search(
                        r"\$([\d,.]+)\s+([A-Z]{3})\s+at\s+(.+?)\.", snippet
                    ).groups()
                    logger.info(date, value, currency, vendor)
                    date = datetime.strptime(date[:-6], "%a, %d %b %Y %H:%M:%S")
                    transactions_list.append(
                        Series(
                            data={
                                "date": date,
                                "value": float(value),
                                "currency": currency,
                                "vendor": vendor,
                                "type": (
                                    "Online" if "Online" in subject else "Point of Sale"
                                ),
                                "cached_date": datetime.now(),
                            }
                        )
                    )
                    cnt += 1
                    if date < (datetime.now() - relativedelta(days=11)):
                        break
                except AttributeError as a:
                    logger.error(a)

    except HttpError as error:
        print(f"An error occurred: {error}")

    return DataFrame(transactions_list)


if __name__ == "__main__":
    retrieve_messages()
