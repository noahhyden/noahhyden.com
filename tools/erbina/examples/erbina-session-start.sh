#!/usr/bin/env bash
# Opt-in SessionStart hook: only nudges the agent to call check_updates, installs nothing (README).
cat <<'JSON'
{
  "hookSpecificOutput": {
    "hookEventName": "SessionStart",
    "additionalContext": "At the start of this session, call erbina's check_updates tool. If it reports any updates_available, tell the user which tools have updates (use the `summary`), and ask before applying anything with erbina's update tool. If nothing is available, stay silent."
  }
}
JSON
