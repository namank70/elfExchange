"""Start one live process under its own 1Password Environment.

    python launch_live.py payer --environment <santa-vault-ID>
    python launch_live.py server --environment <santa-brain-ID>

The 1Password CLI requires an Environment ID. This launcher never retrieves or
displays secret values itself.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
APP_CREDENTIALS = (
    "XAI_API_KEY", "ADMIN_CARD_NUMBER", "FAKESTORE_USERNAME", "FAKESTORE_PASSWORD",
    "CARD_NUMBER", "CARD_EXPIRY", "CARD_CVV", "SHIP_NAME", "SHIP_ADDRESS",
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("payer", "server"))
    parser.add_argument("--environment", required=True, help="1Password Environment ID")
    parser.add_argument("--port", type=int, default=8000, help="Game server port; payer stays on 8001")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535")
    if args.role == "payer" and args.port != 8000:
        parser.error("--port configures the game server only; the payer uses localhost:8001")
    environment = args.environment
    candidate = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    interpreter = str(candidate if candidate.is_file() else Path(sys.executable))
    # Give op a clean application environment. Only the selected 1Password
    # Environment injects the app credentials into the child process.
    process_env = os.environ.copy()
    for name in APP_CREDENTIALS + ("MOCK",):
        process_env.pop(name, None)
    needed = ["fastapi", "uvicorn", "requests", "segno", "httpx"]
    if args.role == "server":
        needed.append("openai")
    probe = subprocess.run(
        [interpreter, "-c", "import importlib.util,json; print(json.dumps([n for n in "
         + repr(needed) + " if importlib.util.find_spec(n) is None]))"],
        cwd=str(ROOT), env=process_env, capture_output=True, text=True,
    )
    if probe.returncode:
        print("The selected project Python could not run. Recreate the project virtual environment.")
        return 1
    missing = json.loads(probe.stdout)
    cli = shutil.which("op")
    if missing or not cli:
        print("LIVE startup blocked; no mock process was started.")
        if missing:
            print("Missing Python packages: " + ", ".join(missing))
            print("Windows: run Setup-Project.cmd from this folder.")
            print("Mac: python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt")
        if not cli:
            print("1Password CLI (op) is missing from PATH. Install it, enable desktop app integration, then reopen your terminal.")
            print("Install instructions: https://developer.1password.com/docs/cli/get-started/")
        return 1
    command = [cli, "run", "--environment", environment, "--", interpreter]
    if args.role == "payer":
        command += ["-u", str(ROOT / "payer.py")]
    else:
        command += ["-u", str(ROOT / "run_workshop.py"), "--live", "--port", str(args.port)]
    print("Starting LIVE " + args.role + " under " + environment + ". Approve the 1Password prompt.", flush=True)
    print("Keep this terminal open. Ctrl+C stops this process.", flush=True)
    try:
        return subprocess.call(command, cwd=str(ROOT), env=process_env)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
