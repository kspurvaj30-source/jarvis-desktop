from __future__ import annotations

import argparse

from jarvis.assistant import JarvisChat
from jarvis.commands import LocalCommands
from jarvis.config import load_settings
from jarvis.speech import Listener, Speaker


def main() -> None:
    parser = argparse.ArgumentParser(description="JARVIS Desktop assistant")
    parser.add_argument("--voice", action="store_true", help="listen through the microphone and speak replies")
    args = parser.parse_args()

    settings = load_settings()
    speaker = Speaker(enabled=args.voice)
    commands = LocalCommands(settings.data_dir)
    chat = JarvisChat(settings.api_key, settings.model) if settings.api_key else None
    listener = Listener() if args.voice else None

    speaker.say("JARVIS is ready. Say help for supported local commands.")
    if chat is None:
        print("Tip: add OPENAI_API_KEY to .env to enable AI chat.")

    while True:
        try:
            user_text = listener.listen() if listener else input("You: ")
        except (EOFError, KeyboardInterrupt):
            speaker.say("Goodbye.")
            return
        except Exception as error:
            speaker.say(f"I could not hear you: {error}")
            continue

        result = commands.handle(user_text)
        if result.handled:
            speaker.say(result.reply)
            if result.should_exit:
                return
            continue
        if chat is None:
            speaker.say("AI chat is not configured. Add OPENAI_API_KEY to .env, or say help.")
            continue
        try:
            speaker.say(chat.reply(user_text))
        except Exception as error:
            speaker.say(f"I could not reach the AI service: {error}")


if __name__ == "__main__":
    main()

