# JARVIS Desktop

A Windows-friendly personal assistant rebuilt from the supplied prototypes. It has a dependable text interface by default, optional microphone input and spoken replies, a small set of explicit local commands, persistent reminders, and OpenAI Responses API chat for everything else.

## Safety and privacy

- Your OpenAI key is read from `.env` or the `OPENAI_API_KEY` environment variable; it is never stored in source control.
- Browser actions happen only when you explicitly type or say one of the supported commands.
- The assistant does not execute shell commands, click the screen, send email, or control hardware.
- Reminders are saved locally in `data/reminders.json`, which is excluded from Git.

## Install on Windows

In PowerShell, from this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[voice,dev]"
Copy-Item .env.example .env
```

Open `.env` and set `OPENAI_API_KEY` to an API key from your OpenAI Platform project. Then start JARVIS:

```powershell
jarvis
```

It works in text mode even without an API key; built-in commands still work. For microphone mode, run `jarvis --voice`. The voice extra installs both SpeechRecognition and PyAudio.

## Commands

| Say or type | Result |
| --- | --- |
| `help` | Show supported commands |
| `what time is it` | Read the local time |
| `open youtube`, `open google`, `open github` | Open that site in your browser |
| `remind me to call Mum` | Save a local reminder |
| `list reminders` | Display saved reminders |
| `delete reminder 2` | Remove a reminder |
| `quit` | Exit safely |

Any other request is sent to OpenAI only after `OPENAI_API_KEY` is configured.

## GitHub publishing

This folder is prepared as a Git repository locally after setup. To publish it, create an empty GitHub repository, then run:

```powershell
git remote add origin https://github.com/YOUR-ACCOUNT/jarvis-desktop.git
git branch -M main
git push -u origin main
```

Do not upload `.env`, API keys, recordings, or `data/`.

