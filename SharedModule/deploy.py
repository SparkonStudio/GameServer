#!/usr/bin/env python3
"""Puts the shared module on one environment of a game's Unity project and checks that it answers.

  python3 SharedModule/deploy.py --project <Unity project id> --env testing [--dry-run]

Needs the .NET SDK 7 or later and the UGS CLI (npm install -g ugs@2.1.0).
The service account's key: the variables UGS_CLI_SERVICE_KEY_ID and UGS_CLI_SERVICE_SECRET_KEY, or a file with
{"keyId": "...", "secretKey": "..."} given with --key-file. It is never printed nor put on a command line.
"""
import argparse, base64, json, os, pathlib, stat, subprocess, sys, urllib.error, urllib.request

MODULE = "GameServerModule"
API = "https://services.api.unity.com"
HERE = pathlib.Path(__file__).resolve().parent


def load_key(path):
    if path:
        file = pathlib.Path(path).expanduser()
        if stat.S_IMODE(file.stat().st_mode) & 0o077: sys.exit(f"{file} can be read by others: chmod 600 it first.")
        data = json.loads(file.read_text())
        return data["keyId"].strip(), data["secretKey"].strip()
    key = os.environ.get("UGS_CLI_SERVICE_KEY_ID"), os.environ.get("UGS_CLI_SERVICE_SECRET_KEY")
    if not all(key): sys.exit("No key: set UGS_CLI_SERVICE_KEY_ID and UGS_CLI_SERVICE_SECRET_KEY, or give --key-file.")
    return key


def call(url, auth, body=None):
    request = urllib.request.Request(url, None if body is None else json.dumps(body).encode(),
                                     {"Authorization": auth, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as reply: return json.load(reply)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code} from {url.split('?')[0]}: {error.read().decode(errors='replace')[:400]}")
    except urllib.error.URLError as error:
        sys.exit(f"Can not reach {url.split('?')[0]}: {error.reason}. For a certificate error on a Mac, run this with /usr/bin/python3.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", required=True, help="cloudProjectId in the game's ProjectSettings.asset")
    parser.add_argument("--env", required=True, help="environment name: testing, production")
    parser.add_argument("--key-file")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check-only", action="store_true", help="only ask the deployed module if it answers")
    args = parser.parse_args()
    key_id, secret = load_key(args.key_file)
    basic = "Basic " + base64.b64encode(f"{key_id}:{secret}".encode()).decode()

    environments = {e["name"]: e["id"] for e in call(f"{API}/unity/v1/projects/{args.project}/environments", basic)["results"]}
    if args.env not in environments: sys.exit(f"No environment '{args.env}' in this project, only: {', '.join(environments)}")

    if not args.check_only:
        # The folder, not the .ccmr: UGS CLI 2.1.0 skips a .ccmr given by itself and still ends with success.
        # Never --reconcile, which deletes what is not deployed here.
        command = ["ugs", "deploy", str(HERE), "-p", args.project, "-e", args.env, "-s", "cloud-code-modules", "--json"]
        if args.dry_run: command.append("--dry-run")
        done = subprocess.run(command, env={**os.environ, "UGS_CLI_SERVICE_KEY_ID": key_id, "UGS_CLI_SERVICE_SECRET_KEY": secret},
                              stdout=subprocess.PIPE, text=True)
        print(done.stdout)
        if done.returncode: sys.exit(done.returncode)
        if MODULE not in done.stdout: sys.exit(f"The UGS CLI did not take {MODULE}: nothing was deployed.")
        if args.dry_run: return

    # One scope by name: with none named a token takes all of them, and Unity refuses more than 200.
    token = call(f"{API}/auth/v1/token-exchange?projectId={args.project}&environmentId={environments[args.env]}", basic, {"scopes": ["cloud_code.modules.get"]})["accessToken"]
    answer = call(f"https://cloud-code.services.api.unity.com/v1/projects/{args.project}/modules/{MODULE}/HealthCheck", "Bearer " + token, {"params": {}})
    if "Cloud Code module online" not in json.dumps(answer): sys.exit(f"{MODULE} does not answer as expected: {json.dumps(answer)[:400]}")
    print(f"{MODULE} is online in '{args.env}'.")


if __name__ == "__main__":
    main()
