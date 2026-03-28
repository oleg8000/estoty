#!/usr/bin/env python3
import argparse
import requests
import json

parser = argparse.ArgumentParser()
parser.add_argument("--host", default="http://127.0.0.1:7350", help="Nakama server")
parser.add_argument("--server-key", default="ZGVmYXVsdGtleTpbXQ==", help="Nakama server key (Base64 encoded)")
parser.add_argument("--s2s-key", default="estoty_s2s_key", help="Nakama S2S (server-to-server) HTTP key")
args = parser.parse_args()

host = args.host
SERVER_KEY = args.server_key
S2S_KEY = args.s2s_key


def run(name, test):
    test()
    print(f"PASS: {name}")


def authenticate():
    resp = requests.post(
        f"{host}/v2/account/authenticate/device?create=true",
        headers={"Authorization": f"Basic {SERVER_KEY}"},
        json={"id": "test-user-device"},
    )
    resp.raise_for_status()
    return resp.json()["token"]


def test_update_metadata(token):
    resp = requests.post(
        f"{host}/v2/rpc/update_metadata",
        headers={"Authorization": f"Bearer {token}"},
        json='{"level": 5, "clan": "wolves"}',
    )
    resp.raise_for_status()
    payload = json.loads(resp.json()["payload"])
    assert payload["success"] is True
    assert payload["metadata"]["level"] == 5
    assert payload["metadata"]["clan"] == "wolves"

    resp = requests.post(
        f"{host}/v2/rpc/update_metadata",
        headers={"Authorization": f"Bearer {token}"},
        json='{"level": 6, "clan": "witches"}',
    )
    resp.raise_for_status()
    payload = json.loads(resp.json()["payload"])
    assert payload["success"] is True
    assert payload["metadata"]["level"] == 6
    assert payload["metadata"]["clan"] == "witches"


def test_update_metadata_invalid_json(token):
    resp = requests.post(
        f"{host}/v2/rpc/update_metadata",
        headers={"Authorization": f"Bearer {token}"},
        json="not valid json",
    )
    assert resp.status_code != 200 or resp.json().get("code") == 3


def test_get_game_config(token):
    resp = requests.post(
        f"{host}/v2/rpc/get_game_config",
        headers={"Authorization": f"Bearer {token}"},
        json="",
    )
    resp.raise_for_status()
    payload = json.loads(resp.json()["payload"])
    assert payload["welcome_message"] == "Welcome to Estoty!"
    assert payload["xp_rate"] == 1.5
    assert payload["rarity_options"] == ["common", "uncommon", "rare", "epic", "legendary"]


def test_s2s_action_ok():
    resp = requests.post(
        f"{host}/v2/rpc/s2s_action?http_key={S2S_KEY}&unwrap",
        json="",
    )
    resp.raise_for_status()
    assert resp.text == "" or resp.text == '""'


def test_s2s_action_rejected(token):
    resp = requests.post(
        f"{host}/v2/rpc/s2s_action",
        headers={"Authorization": f"Bearer {token}"},
        json="",
    )
    assert resp.status_code == 403 or resp.json().get("code") == 7


print("Authenticating...")
token = authenticate()
print(f"Token: {token[:20]}...\n")

run("update_metadata", lambda: test_update_metadata(token))

run("update_metadata_invalid_json", lambda: test_update_metadata_invalid_json(token))

run("get_game_config", lambda: test_get_game_config(token))

run("s2s_action (s2s)", test_s2s_action_ok)

run("s2s_action rejected client call", lambda: test_s2s_action_rejected(token))
