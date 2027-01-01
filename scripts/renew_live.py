"""Local Windows launcher for the live Codex YouTube server. No credential logging."""
import json
import os
from pathlib import Path
import queue
import re
import subprocess as sp
import sys
import threading
import time
import tomllib

CONFIG = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
PS = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
DOCKER = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Docker/Docker/resources/bin/docker.exe"
SILENT = dict(stdout=sp.DEVNULL, stderr=sp.DEVNULL)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def installation(item):
    args = item.get("args", [])
    require(item.get("enabled", True) and args[-2:] == ["-Mode", "live"]
            and args.count("-File") == 1 and args.index("-File") == len(args) - 4,
            "Expected an enabled Codex entry with -File followed by the launcher and -Mode live.")
    path = Path(args[-3])
    require(path.is_absolute() and path.parts[-2:] == ("scripts", "start-mcp.ps1") and path.is_file(),
            "Check the absolute path to scripts/start-mcp.ps1 in Codex settings.")
    return path.resolve().parent.parent


def settings():
    item = tomllib.loads(CONFIG.read_text(encoding="utf-8-sig"))["mcp_servers"]["educational-video-curator"]
    root = installation(item)
    profile = item["env"]["CURATOR_PROFILE"]
    client = Path(item["env"]["GOOGLE_CLIENT_FILE"])
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,60}", profile), "Invalid live profile.")
    require(client.is_file(), "Restore the Google desktop JSON referenced in Codex settings.")
    require((root / "target/curator.jar").is_file() and (root / ".local/db-password").is_file(),
            "The live jar or local database settings are missing.")
    java = next((root / ".tools").glob("jdk-21*/bin/java.exe"), None)
    if not java and os.getenv("JAVA_HOME"):
        java = Path(os.environ["JAVA_HOME"]) / "bin/java.exe"
    require(java and java.is_file() and PS.is_file() and DOCKER.is_file(), "Check JDK 21, PowerShell and Docker Desktop.")
    env = os.environ.copy()
    for k in ("DB_PASSWORD", "DB_JDBC_URL", "DB_USERNAME", "COMPOSE_FILE", "COMPOSE_PROJECT_NAME"):
        env.pop(k, None)
    env.update(CURATOR_MODE="live", CURATOR_PROFILE=profile, GOOGLE_CLIENT_FILE=str(client),
               PATH=str(DOCKER.parent) + os.pathsep + env["PATH"])
    return root, java, env


def database(root, env):
    print("[2/4] Checking Docker Desktop and starting local PostgreSQL...")
    if sp.run([DOCKER, "info"], timeout=30, **SILENT).returncode:
        print("Starting Docker Desktop. This may take a couple of minutes.")
        require(sp.run([DOCKER, "desktop", "start", "--timeout", "150"],
                       timeout=165, **SILENT).returncode == 0,
                "Open Docker Desktop, wait for the Linux engine, then try again.")
    require(sp.run([PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    root / "scripts/start-db.ps1"], cwd=root, env=env, timeout=150,
                   **SILENT).returncode == 0, "PostgreSQL failed to start. Check Docker Desktop and port 55432.")


def verify(root, java, env):
    print("[4/4] Checking a public video through a fresh live MCP process...")
    jar = root / "target/curator.jar"
    child_env = dict(env, DB_PASSWORD=(root / ".local/db-password").read_text().strip())
    proc = sp.Popen([java, "-Djdk.net.unixdomain.tmpdir=" + str(jar.parent), "-jar", jar, "mcp"],
                    cwd=root, env=child_env, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.DEVNULL,
                    encoding="utf-8")
    lines = queue.Queue()

    def read():
        try:
            for line in proc.stdout:
                lines.put(line)
        finally:
            lines.put(None)

    def send(method, params, ident=None):
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if ident is not None:
            msg["id"] = ident
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        if ident is None:
            return
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            line = lines.get(timeout=max(.1, deadline - time.monotonic()))
            require(line, "The live server stopped during startup. Check the database.")
            response = json.loads(line)
            if response.get("id") == ident:
                require("result" in response, "The live server rejected the MCP request.")
                return response["result"]
        raise TimeoutError

    threading.Thread(target=read, daemon=True).start()
    try:
        send("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                clientInfo=dict(name="interview-check", version="1")), 1)
        send("notifications/initialized", {})
        result = send("tools/call", dict(name="get_video_overview",
                      arguments=dict(videoInput="WUvTyaaNkzM")), 2)
        body = result["structuredContent"]
        code = body.get("code", "UNVERIFIED")
        code = code if isinstance(code, str) and re.fullmatch("[A-Z_]{1,48}", code) else "UNVERIFIED"
        require(body.get("fixture") is False and body.get("status") == "ok"
                and body["data"]["video"]["id"] == "WUvTyaaNkzM",
                "Live lookup failed (" + code + "). Check Google access and your connection.")
    finally:
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
        try:
            proc.wait(timeout=8)
        except sp.TimeoutExpired:
            proc.kill()
            proc.wait()


def main(check_only=False):
    print("[1/4] Reading the live YouTube profile from Codex...")
    root, java, env = settings()
    if check_only:
        print("Live settings found. No login or network request made.")
        return
    database(root, env)
    print("[3/4] Choose your live YouTube account in Google and review the permissions.")
    print("Keep this window open. Complete sign-in within three minutes.")
    rc = sp.run([PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                 root / "scripts/admin.ps1", "-Mode", "live", "auth", "login"],
                cwd=root, env=env).returncode
    require(rc == 0, "Sign-in did not finish. Double-click the launcher to try again.")
    verify(root, java, env)
    print("\nREADY - Live YouTube lookup passed (fixture: false).")
    print("If Codex is open, quit and reopen it before your demo. Leave Docker running.")


if __name__ == "__main__":
    try:
        require(sys.argv[1:] in ([], ["--check-only"]), "Unexpected option.")
        main(check_only=bool(sys.argv[1:]))
    except (TimeoutError, queue.Empty, sp.TimeoutExpired):
        sys.exit("Timed out. Check Docker and your internet connection, then try again.")
    except RuntimeError as error:
        sys.exit(str(error))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        sys.exit("Could not finish (" + type(error).__name__ + "). Check Codex settings and the local installation.")
