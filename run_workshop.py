"""Run the integrated workshop. Mock is the default; live mode is explicit.

    python run_workshop.py
    op run --environment <santa-brain ID> -- python run_workshop.py --live
"""
import argparse
import importlib.util
import os
from pathlib import Path
import sys
from urllib.parse import quote


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Use Grok and the separate 1Password payer")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    parser.add_argument("--host", default="127.0.0.1", help="Use 0.0.0.0 only when LAN access is needed")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535")
    required = ["fastapi", "uvicorn", "segno", "pydantic", "requests"]
    if args.live:
        required.append("openai")
    missing = [name for name in required if importlib.util.find_spec(name) is None]
    if missing:
        print("Missing packages: " + ", ".join(missing))
        print("From this project folder, run: python -m pip install -r requirements.txt")
        return 1
    if args.live:
        if not os.environ.get("XAI_API_KEY"):
            print("Start live mode under the santa-brain 1Password Environment; XAI_API_KEY is required.")
            print("Start payer.py separately under santa-vault first. No secret values belong in files.")
            return 1
        os.environ.pop("MOCK", None)
    else:
        # Even a shell configured for live mode starts a credential-free mock round here.
        os.environ["MOCK"] = "1"
    os.environ["PORT"] = str(args.port)
    import server
    import uvicorn

    for name in ("phone.html", "screen.html"):
        if not (Path(server.STATIC) / name).is_file():
            print("Missing frontend page: static/" + name)
            return 1
    if args.live:
        try:
            server.payer_json("/config")
            server.store.catalog()
        except Exception:
            print("Live preflight failed. Check the separate payer and store connectivity, then retry.")
            return 1
    base = "http://127.0.0.1:" + str(args.port)
    print("\nElf Exchange: " + ("LIVE backend (test orders only)" if args.live else "MOCK backend; no Grok, 1Password or internet needed"))
    print("Workshop:     " + base + "/")
    print("Another elf:  " + base + "/?new=1")
    print("Public room:  " + base + "/screen")
    print("Host control: " + base + "/screen?key=" + quote(server.HOST_KEY, safe=""))
    print("Keep this terminal open. Ctrl+C stops the room; restarting clears its in-memory state.\n", flush=True)
    # Avoid logging query strings containing player passes or host controls.
    uvicorn.run(server.app, host=args.host, port=args.port, log_level="warning", access_log=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
