from jarvis.commands import LocalCommands


def test_reminder_lifecycle(tmp_path):
    commands = LocalCommands(tmp_path)
    assert commands.handle("remind me to call Mum").reply == "Saved reminder: call Mum"
    assert "1. call Mum" in commands.handle("list reminders").reply
    assert commands.handle("delete reminder 1").reply == "Deleted reminder: call Mum"
    assert commands.handle("list reminders").reply == "You have no saved reminders."


def test_quit_is_explicit(tmp_path):
    result = LocalCommands(tmp_path).handle("quit")
    assert result.handled is True
    assert result.should_exit is True
