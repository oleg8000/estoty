# Estoty

## Description

This is the implementation of the test task.

Custom Nakama game server with Go runtime plugins. Implements server-side RPC functions for a game backend:

- **update_metadata** — updates user (account) metadata by adding any information from the caller
- **get_game_config** — returns the game configuration file (welcome message, XP rate, rarity options)
- **s2s_action** — PRIVATE RPC method (private = possibility to call it only with s2s key), on which base to return a successful status code (no need to return any response message)

The server runs via Docker Compose with Nakama and PostgreSQL. Go plugins are compiled using a multi-stage Docker build with `nakama-pluginbuilder`.

## Developer notes

Any script has `--help` option.

### server.py

CLI tool for managing the Nakama server and sending RPC requests.

Examples:

```
./server.py --rebuild        # Stop, rebuild nakama image, and restart - need after update sources
./server.py --logs           # Show formatted Nakama logs

./server.py --request update_metadata --user oleg-device --payload '{"name":"oleg"}' --rebuild --logs       # update Nakama by new customization, run request and show logs
```

Note: `--request` option implicitly runs Nakama locally if it is not launched.

### test.py

Automated test suite that validates all RPC endpoints.

Code in master always should pass the tests:

```
PASS: update_metadata
PASS: update_metadata_invalid_json
PASS: get_game_config
PASS: s2s_action (s2s)
PASS: s2s_action rejected client call
```
