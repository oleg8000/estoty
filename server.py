#!/usr/bin/env python3
import argparse
import json
import subprocess
import time
import requests
import yaml

HOST = "http://127.0.0.1:7350"
SERVER_KEY = "ZGVmYXVsdGtleTpbXQ=="  # defaultkey:[]


def load_s2s_key():
    with open("local.yml") as f:
        config = yaml.safe_load(f)
    key = config.get("runtime", {}).get("http_key")
    assert key, "http_key not found in local.yml"
    return key


def is_running():
    result = subprocess.run(
        ["docker", "compose", "ps", "--status", "running", "--format", "{{.Service}}"],
        capture_output=True, text=True,
    )
    services = result.stdout.strip().splitlines()
    return "nakama" in services and "postgres" in services


def wait_for_nakama(timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            resp = requests.get(f"{HOST}/healthcheck", timeout=2)
            if resp.status_code == 200:
                return True
        except requests.ConnectionError:
            pass
        time.sleep(1)
    return False


def start():
    if is_running():
        print("Services already running")
        assert wait_for_nakama(), "Nakama is not responding on healthcheck"
        print("Nakama is healthy")
        return
    print("Starting services...")
    subprocess.run(["docker", "compose", "up", "-d"], check=True)
    print("Waiting for Nakama to become healthy...")
    assert wait_for_nakama(), "Nakama failed to start within timeout"
    print("Nakama is healthy")


def rebuild():
    print("Stopping nakama...")
    subprocess.run(["docker", "compose", "stop", "nakama"], check=True)
    subprocess.run(["docker", "compose", "rm", "-f", "nakama"], check=True)
    print("Rebuilding and starting nakama...")
    subprocess.run(["docker", "compose", "up", "-d", "--build", "nakama"], check=True)
    print("Waiting for Nakama to become healthy...")
    assert wait_for_nakama(timeout=60), "Nakama failed to start after rebuild"
    print("Nakama is healthy")


def authenticate(user):
    resp = requests.post(
        f"{HOST}/v2/account/authenticate/device?create=true",
        headers={"Authorization": f"Basic {SERVER_KEY}"},
        json={"id": user},
    )
    assert resp.status_code == 200, f"Authentication failed: {resp.status_code} {resp.text}"
    return resp.json()["token"]


def do_request(name, user, payload, s2s):
    start()
    if s2s:
        s2s_key = load_s2s_key()
        resp = requests.post(
            f"{HOST}/v2/rpc/{name}?http_key={s2s_key}&unwrap",
            json=payload if payload else "",
        )
        assert resp.status_code == 200, f"S2S RPC '{name}' failed: {resp.status_code} {resp.text}"
        print(resp.text if resp.text else "(empty response)")
    else:
        print(f"Authenticating as '{user}'...")
        token = authenticate(user)
        body = payload if payload else ""
        resp = requests.post(
            f"{HOST}/v2/rpc/{name}",
            headers={"Authorization": f"Bearer {token}"},
            json=body,
        )
        assert resp.status_code == 200, f"RPC '{name}' failed: {resp.status_code} {resp.text}"
        print(resp.json())


def logs():
    result = subprocess.run(["docker", "compose", "logs", "nakama", "--no-log-prefix"], capture_output=True, text=True)
    for line in result.stdout.strip().splitlines():
        try:
            entry = json.loads(line)
            level = entry.get("level", "?").upper()
            ts = entry.get("ts", "")
            msg = entry.get("msg", "")
            caller = entry.get("caller", "")
            error = entry.get("error", "")
            out = f"[{level}] {ts} {caller} | {msg}"
            if error:
                out += f" | {error}"
            print(out)
        except json.JSONDecodeError:
            print(line)


parser = argparse.ArgumentParser(description="Manage Nakama server and send requests")
parser.add_argument("--rebuild", action="store_true", help="Remove all docker images/volumes, rebuild and start")
parser.add_argument("--logs", action="store_true", help="Show logs from Nakama")
parser.add_argument("--request", choices=["update_metadata", "get_game_config", "s2s_action"], help="RPC request name to call")
parser.add_argument("--payload", help="JSON payload for the request")
auth_group = parser.add_mutually_exclusive_group()
auth_group.add_argument("--user", help="User device ID for authentication")
auth_group.add_argument("--s2s", action="store_true", help="Send request as server-to-server (uses http_key from local.yml)")
args = parser.parse_args()

if args.user:
    assert args.request, "--request is required when using --user"
if args.s2s:
    assert args.request, "--request is required when using --s2s"
if args.payload:
    assert args.request, "--request is required when using --payload"

if args.rebuild:
    rebuild()

if args.request:
    do_request(args.request, args.user, args.payload, args.s2s)

if args.logs:
    logs()
