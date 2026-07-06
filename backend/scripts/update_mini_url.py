#!/usr/bin/env python3
import json
import urllib.request
import urllib.error
import sys
from pathlib import Path

NGROK_API = "http://127.0.0.1:4040/api/tunnels"
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def get_ngrok_url(timeout=2):
    try:
        with urllib.request.urlopen(NGROK_API, timeout=timeout) as resp:
            data = json.load(resp)
        for t in data.get("tunnels", []):
            # prefer https tunnels
            if t.get("proto") == "https":
                return t.get("public_url")
        # fallback: first tunnel public_url
        if data.get("tunnels"):
            return data["tunnels"][0].get("public_url")
        return None
    except Exception as e:
        print("Error contacting ngrok API:", e, file=sys.stderr)
        return None


def update_env(url: str):
    if not ENV_PATH.exists():
        print(f"{ENV_PATH} not found.", file=sys.stderr)
        sys.exit(1)
    text = ENV_PATH.read_text(encoding="utf-8")
    key = "MINI_APP_URL"
    new_line = f"{key}={url}\n"

    import re
    if re.search(rf"^{key}=.*$", text, flags=re.M):
        text = re.sub(rf"^{key}=.*$", new_line.rstrip(), text, flags=re.M)
        if not text.endswith("\n"):
            text += "\n"
    else:
        if not text.endswith("\n"):
            text += "\n"
        text += new_line

    ENV_PATH.write_text(text, encoding="utf-8")
    print(f"Updated {ENV_PATH} with {key}={url}")


def main():
    url = get_ngrok_url()
    if not url:
        print("ngrok HTTPS tunnel not found. Make sure ngrok is running and exposing your frontend dev port.", file=sys.stderr)
        sys.exit(2)
    print("Found ngrok URL:", url)
    update_env(url)


if __name__ == "__main__":
    main()
