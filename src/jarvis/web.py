from __future__ import annotations

import base64
import html
import json
import os
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field

from jarvis.commands import LocalCommands
from jarvis.config import load_settings


GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]


class GmailDraft(BaseModel):
    to: EmailStr
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10_000)


class SendRequest(GmailDraft):
    confirm: bool = False


class CallRequest(BaseModel):
    to: str = Field(min_length=7, max_length=32)
    message: str = Field(min_length=1, max_length=1_000)
    confirm: bool = False


class CommandRequest(BaseModel):
    command: str = Field(min_length=1, max_length=500)


class GmailGateway:
    def __init__(self, data_dir: Path) -> None:
        self.token_path = data_dir / "gmail-token.json"

    @property
    def client_secret_path(self) -> Path:
        raw_path = os.getenv("GOOGLE_CLIENT_SECRET_FILE", ".credentials/google-client-secret.json")
        return Path(raw_path)

    def configured(self) -> bool:
        return self.client_secret_path.exists()

    def connected(self) -> bool:
        return self.token_path.exists()

    def connect(self) -> None:
        if not self.configured():
            raise HTTPException(400, "Gmail is not configured. Add your Google OAuth client JSON first.")
        from google_auth_oauthlib.flow import InstalledAppFlow

        flow = InstalledAppFlow.from_client_secrets_file(str(self.client_secret_path), GMAIL_SCOPES)
        credentials = flow.run_local_server(port=0)
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        self.token_path.write_text(credentials.to_json(), encoding="utf-8")

    def _service(self):
        if not self.connected():
            raise HTTPException(401, "Connect Gmail before using email actions.")
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        credentials = Credentials.from_authorized_user_file(str(self.token_path), GMAIL_SCOPES)
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            self.token_path.write_text(credentials.to_json(), encoding="utf-8")
        if not credentials.valid:
            raise HTTPException(401, "Gmail authorization expired. Connect Gmail again.")
        return build("gmail", "v1", credentials=credentials, cache_discovery=False)

    def unread_messages(self) -> list[dict[str, str]]:
        service = self._service()
        response = service.users().messages().list(userId="me", labelIds=["INBOX", "UNREAD"], maxResults=10).execute()
        messages: list[dict[str, str]] = []
        for item in response.get("messages", []):
            message = service.users().messages().get(
                userId="me", id=item["id"], format="metadata", metadataHeaders=["From", "Subject"]
            ).execute()
            headers = {header["name"].lower(): header["value"] for header in message.get("payload", {}).get("headers", [])}
            messages.append({"id": item["id"], "from": headers.get("from", "Unknown sender"), "subject": headers.get("subject", "(no subject)")})
        return messages

    @staticmethod
    def _encoded_message(payload: GmailDraft) -> str:
        message = EmailMessage()
        message["To"] = str(payload.to)
        message["Subject"] = payload.subject
        message.set_content(payload.body)
        return base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

    def create_draft(self, payload: GmailDraft) -> str:
        response = self._service().users().drafts().create(userId="me", body={"message": {"raw": self._encoded_message(payload)}}).execute()
        return response["id"]

    def send(self, payload: SendRequest) -> str:
        response = self._service().users().messages().send(userId="me", body={"raw": self._encoded_message(payload)}).execute()
        return response["id"]


class CallingGateway:
    @staticmethod
    def configured() -> bool:
        return os.getenv("CALLS_ENABLED", "false").lower() == "true" and all(
            os.getenv(key) for key in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER")
        )

    def place_call(self, request: CallRequest) -> str:
        if not self.configured():
            raise HTTPException(400, "Calling is not configured. Add Twilio credentials and enable calls in .env.")
        from twilio.rest import Client

        client = Client(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"])
        safe_message = html.escape(request.message)
        call = client.calls.create(to=request.to, from_=os.environ["TWILIO_FROM_NUMBER"], twiml=f"<Response><Say>{safe_message}</Say></Response>")
        return call.sid


def create_app() -> FastAPI:
    load_dotenv()
    settings = load_settings()
    local_commands = LocalCommands(settings.data_dir)
    gmail = GmailGateway(settings.data_dir)
    calling = CallingGateway()
    app = FastAPI(title="JARVIS Control Center", docs_url=None, redoc_url=None)
    static_dir = Path(__file__).parent / "web_static"
    app.mount("/assets", StaticFiles(directory=static_dir), name="assets")

    @app.get("/")
    def home() -> FileResponse:
        return FileResponse(static_dir / "index.html")

    @app.get("/api/status")
    def status() -> dict[str, bool]:
        return {"gmailConfigured": gmail.configured(), "gmailConnected": gmail.connected(), "callingConfigured": calling.configured()}

    @app.post("/api/commands")
    def run_command(request: CommandRequest) -> dict[str, Any]:
        result = local_commands.handle(request.command)
        return {"handled": result.handled, "reply": result.reply, "shouldExit": result.should_exit}

    @app.post("/api/gmail/connect")
    def connect_gmail() -> dict[str, str]:
        gmail.connect()
        return {"message": "Gmail connected successfully."}

    @app.get("/api/gmail/unread")
    def unread_email() -> dict[str, list[dict[str, str]]]:
        return {"messages": gmail.unread_messages()}

    @app.post("/api/gmail/drafts")
    def create_gmail_draft(payload: GmailDraft) -> dict[str, str]:
        return {"draftId": gmail.create_draft(payload), "message": "Draft created. It was not sent."}

    @app.post("/api/gmail/send")
    def send_email(payload: SendRequest) -> dict[str, str]:
        if not payload.confirm:
            raise HTTPException(400, "Sending requires confirm=true from the final browser confirmation.")
        return {"messageId": gmail.send(payload), "message": "Email sent."}

    @app.post("/api/calls")
    def make_call(payload: CallRequest) -> dict[str, str]:
        if not payload.confirm:
            raise HTTPException(400, "Calling requires confirm=true from the final browser confirmation.")
        return {"callSid": calling.place_call(payload), "message": "Call initiated."}

    return app


app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run("jarvis.web:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
