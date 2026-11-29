from __future__ import annotations

import json
import re
import webbrowser
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class CommandResult:
    handled: bool
    reply: str = ""
    should_exit: bool = False


class LocalCommands:
    """Small, explicit commands which never execute arbitrary programs."""

    _sites = {
        "youtube": "https://www.youtube.com/",
        "google": "https://www.google.com/",
        "github": "https://github.com/",
    }

    def __init__(self, data_dir: Path) -> None:
        self.reminders_file = data_dir / "reminders.json"

    def handle(self, raw_text: str) -> CommandResult:
        text = raw_text.strip()
        normalized = text.lower().rstrip("?!.")
        if not text:
            return CommandResult(True, "Please say or type a request.")
        if normalized in {"quit", "exit", "goodbye", "bye"}:
            return CommandResult(True, "Goodbye.", should_exit=True)
        if normalized in {"help", "what can you do", "commands"}:
            return CommandResult(True, self._help())
        if normalized in {"time", "what time is it", "tell me the time"}:
            return CommandResult(True, f"It is {datetime.now().strftime('%I:%M %p')}.")
        for site, url in self._sites.items():
            if normalized in {f"open {site}", f"go to {site}"}:
                webbrowser.open_new_tab(url)
                return CommandResult(True, f"Opening {site.title()}.")
        reminder = re.fullmatch(r"remind me to\s+(.+)", text, flags=re.IGNORECASE)
        if reminder:
            item = reminder.group(1).strip()
            self._save_reminder(item)
            return CommandResult(True, f"Saved reminder: {item}")
        if normalized in {"list reminders", "show reminders", "my reminders"}:
            items = self._read_reminders()
            if not items:
                return CommandResult(True, "You have no saved reminders.")
            rendered = "; ".join(f"{index + 1}. {item}" for index, item in enumerate(items))
            return CommandResult(True, f"Your reminders: {rendered}")
        delete = re.fullmatch(r"delete reminder\s+(\d+)", normalized)
        if delete:
            return self._delete_reminder(int(delete.group(1)))
        return CommandResult(False)

    @staticmethod
    def _help() -> str:
        return (
            "You can ask the time, open YouTube, Google, or GitHub, create a reminder, "
            "list reminders, delete a reminder by number, or say quit. Other questions use OpenAI when configured."
        )

    def _read_reminders(self) -> list[str]:
        try:
            payload = json.loads(self.reminders_file.read_text(encoding="utf-8"))
            return [str(item) for item in payload] if isinstance(payload, list) else []
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _write_reminders(self, reminders: list[str]) -> None:
        self.reminders_file.parent.mkdir(parents=True, exist_ok=True)
        self.reminders_file.write_text(json.dumps(reminders, indent=2) + "\n", encoding="utf-8")

    def _save_reminder(self, reminder: str) -> None:
        reminders = self._read_reminders()
        reminders.append(reminder)
        self._write_reminders(reminders)

    def _delete_reminder(self, one_based_index: int) -> CommandResult:
        reminders = self._read_reminders()
        index = one_based_index - 1
        if index < 0 or index >= len(reminders):
            return CommandResult(True, "That reminder number does not exist.")
        removed = reminders.pop(index)
        self._write_reminders(reminders)
        return CommandResult(True, f"Deleted reminder: {removed}")

