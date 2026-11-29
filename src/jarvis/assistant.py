from __future__ import annotations

from openai import OpenAI


SYSTEM_PROMPT = """You are JARVIS, a concise and helpful personal desktop assistant.
Be direct and friendly. Do not claim you performed actions outside this chat.
If someone asks to control their computer, explain that JARVIS only supports its listed explicit local commands."""


class JarvisChat:
    def __init__(self, api_key: str, model: str) -> None:
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def reply(self, user_text: str) -> str:
        response = self.client.responses.create(
            model=self.model,
            instructions=SYSTEM_PROMPT,
            input=user_text,
        )
        return response.output_text or "I did not receive a text response. Please try again."

