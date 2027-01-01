"""Refresh the main-only scheduled YouTube grant. Never dispatch a workflow."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, build_opener
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scheduled_live_read import NoRedirect, ProbeFailure, READ_SCOPE, SECRET_NAMES, TOKEN_URL, read_json

REPO = "htserhsluk/youtube-mcp-server"
ENV = "youtube-scheduled-read"


def cli(*args, value=None):
    gh = shutil.which("gh")
    if not gh:
        raise ProbeFailure("Install GitHub CLI and add gh to PATH.")
    result = subprocess.run([gh, *args], input=value, text=True, capture_output=True,
                            timeout=45, env=dict(os.environ, GH_HOST="github.com", GH_PROMPT_DISABLED="1"))
    if result.returncode:
        raise ProbeFailure("Check GitHub CLI sign-in, network and environment access.")
    return result.stdout.strip()


def validate():
    if cli("api", "user", "--jq", ".login") != REPO.split("/")[0]:
        raise ProbeFailure("Sign in to GitHub CLI as the repository owner.")
    root = f"repos/{REPO}/environments/{ENV}"
    policy = json.loads(cli("api", root)).get("deployment_branch_policy") or {}
    if not policy.get("custom_branch_policies"):
        raise ProbeFailure("Expected a branch-restricted environment.")
    policies = json.loads(cli("api", root + "/deployment-branch-policies"))["branch_policies"]
    if [(p["type"], p["name"]) for p in policies] != [("branch", "main")]:
        raise ProbeFailure("Expected only main to be allowed.")
    if cli("variable", "get", "CURATOR_ENABLE_SCHEDULED_LIVE", "-R", REPO) != "true":
        raise ProbeFailure("Scheduled reads are disabled.")
    entries = json.loads(cli("secret", "list", "-R", REPO, "--env", ENV, "--json", "name,updatedAt"))
    timestamps = {entry["name"]: entry["updatedAt"] for entry in entries}
    if set(timestamps) != set(SECRET_NAMES.values()):
        raise ProbeFailure("Check the existing scheduled secrets before renewal.")
    return timestamps


def client():
    path = os.getenv("CURATOR_SCHEDULED_CLIENT_FILE")
    if not path:
        from tkinter import filedialog
        path = filedialog.askopenfilename(title="Choose the original scheduled YouTube desktop client",
                                          filetypes=[("Desktop OAuth JSON", "*.json")])
    if not path:
        raise ProbeFailure("No desktop client selected.")
    data = json.loads(Path(path).read_text(encoding="utf-8-sig")).get("installed", {})
    if (data.get("project_id") != "educational-video-curator-mcp"
            or not data.get("client_id") or not data.get("client_secret")):
        raise ProbeFailure("Select the scheduled desktop client from the curator project.")
    return data


def authorize(config):
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    callback = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Callback URLs contain one-time codes.

        def do_GET(self):
            uri = urlparse(self.path)
            params = parse_qs(uri.query)
            if uri.path != "/callback" or params.get("state") != [state]:
                self.send_error(400)
                return
            callback.update(params)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b"Return to the weekly launcher to see the verification result.")

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        redirect = f"http://127.0.0.1:{server.server_port}/callback"
        params = dict(client_id=config["client_id"], redirect_uri=redirect, response_type="code",
                      scope=READ_SCOPE, access_type="offline", prompt="consent select_account",
                      state=state, code_challenge=challenge, code_challenge_method="S256")
        server.timeout = 2
        if not webbrowser.open("https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params)):
            raise ProbeFailure("Could not open the browser.")
        end = time.monotonic() + 420
        while not callback and time.monotonic() < end:
            server.handle_request()
    if "error" in callback or len(callback.get("code", [])) != 1:
        raise ProbeFailure("Consent declined or timed out.")
    data = dict(code=callback["code"][0], code_verifier=verifier, client_id=config["client_id"],
                client_secret=config["client_secret"], grant_type="authorization_code", redirect_uri=redirect)
    return read_json(build_opener(NoRedirect()), Request(TOKEN_URL, data=urlencode(data).encode()),
                     "Google did not accept the authorization code.")


def rotate(token, before):
    if (set(token.get("scope", "").split()) != {READ_SCOPE}
            or token.get("token_type", "").lower() != "bearer" or not token.get("refresh_token")):
        raise ProbeFailure("Expected a read-only offline grant. Nothing changed.")
    if validate() != before:
        raise ProbeFailure("GitHub settings changed during sign-in. Try again.")
    name = SECRET_NAMES["refresh_token"]
    cli("secret", "set", name, "-R", REPO, "--env", ENV, value=token["refresh_token"])
    for delay in (1, 2, 4):
        time.sleep(delay)
        after = validate()
        if after[name] != before[name]:
            return
    raise ProbeFailure("Check GitHub. The new secret timestamp could not be confirmed.")


def run(check_only=False):
    print(f"Checking {REPO} / {ENV}...")
    before = validate()
    config = client()
    if check_only:
        print("Settings found. No consent, credential updates or YouTube calls.")
        return
    print("Choose the same YouTube channel as the scheduled check and review read-only access.")
    rotate(authorize(config), before)
    print("DONE - GitHub confirmed the refresh secret update. The next run will verify the channel.")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check-only"]):
        sys.exit("Unexpected option.")
    try:
        run(check_only=bool(sys.argv[1:]))
    except ProbeFailure as error:
        sys.exit(str(error))
    except Exception as error:
        sys.exit("Renewal not confirmed (" + type(error).__name__ + "). Check local setup and connectivity.")
