## Launch and Bash-bridge markers

`AGENT_LAUNCH_MODEL` and `AGENT_LAUNCH_EFFORT` record initial launch state, not
live state after a switch. YA publishes `AGENTCTL_SESSION_ID` through
`BASH_ENV` once the provider reports it: check an ordinary Bash call and treat
that value as the session id (do not substitute a transcript-derived id; report
a host publication defect if still unset once running).

For the full `AGENT_*` / `YEP_*` inventory, wake/browser credentials, and child
propagation rules, read `topics/AGENT_ENV_VARS.md` before using or diagnosing
them.

## Native transcripts

Resolve a YA viewer session or URL to its native rollout with
`ya-session '<YA-session-id-or-viewer-URL>'` (`--text` for summary; pass
`--server http://localhost:3400` outside a launched session). Keep the retained
YA id for coordination and API resources; do not infer a rollout path from a
URL's public id or AAR credential home.

## The server supervising you

The YA server that launched this session also supervises every other live
session on the host, so restarting or reloading it — a restart helper, a
maintenance-port reload, killing its process tree — destroys in-flight work,
including this turn. Treat that as a user action: state `needs restart: <what>`
and continue. To exercise a server change first, start an isolated instance on
another port and profile instead.

## Presenting artifacts

When handing the user an HTML artifact to view, run
`ya-artifact grant <file.html>[#section]` and cite only the URL it prints
(never construct or copy `/a/<token>/` URLs from code or logs). For non-HTML
files or helper failure, give the absolute path. Use `--audience public` only
for remote/relayed clients when the local link does not load; project-specific
capture/artifact commands govern where present.

## Boss-relayed messages

A turn prefixed `User representative:` comes from a Yep Anywhere project boss
relaying or coordinating work on the user's behalf (not the user typing
directly). Answer it normally, route genuine user-only decisions back as
questions, and treat both bossed and boss-started sessions as root (depth 0)
for subagent and `ya-v0` depth.
