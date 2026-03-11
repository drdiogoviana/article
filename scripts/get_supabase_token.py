#!/usr/bin/env python3
import getpass
import json
import os
import sys
import urllib.error
import urllib.request


def _load_env_file(path):
    values = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip("'").strip('"')
                values[key] = val
    except FileNotFoundError:
        return values
    return values


def _get_env_value(name):
    if name in os.environ and os.environ[name]:
        return os.environ[name]
    script_dir = os.path.dirname(os.path.abspath(__file__))
    env_path = os.path.normpath(os.path.join(script_dir, "..", "infra", "compose", ".env"))
    env_file = _load_env_file(env_path)
    return env_file.get(name, "")


def _prompt_email() -> str:
    try:
        with open("/dev/tty", "r+", encoding="utf-8") as tty:
            tty.write("Email: ")
            tty.flush()
            return tty.readline().strip()
    except OSError:
        return input("Email: ").strip()


def _prompt_password() -> str:
    try:
        with open("/dev/tty", "r+", encoding="utf-8") as tty:
            return getpass.getpass("Senha: ", stream=tty)
    except OSError:
        return getpass.getpass("Senha: ")


def main():
    supabase_url = _get_env_value("SUPABASE_URL").rstrip("/")
    anon_key = _get_env_value("SUPABASE_ANON_KEY")

    if not supabase_url or not anon_key:
        print("Erro: SUPABASE_URL ou SUPABASE_ANON_KEY nao definidos.", file=sys.stderr)
        print("Defina no ambiente ou em /workspace/infra/compose/.env", file=sys.stderr)
        sys.exit(1)

    email = _prompt_email()
    password = _prompt_password()

    if not email or not password:
        print("Erro: email e senha sao obrigatorios.", file=sys.stderr)
        sys.exit(1)

    url = f"{supabase_url}/auth/v1/token?grant_type=password"
    payload = json.dumps({"email": email, "password": password}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("apikey", anon_key)
    req.add_header("Authorization", f"Bearer {anon_key}")

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        print(f"Erro HTTP {e.code}: {body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"Erro de rede: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        print("Erro: resposta nao e JSON valido.", file=sys.stderr)
        sys.exit(1)

    token = data.get("access_token", "")
    if not token:
        print("Erro: access_token nao encontrado na resposta.", file=sys.stderr)
        sys.exit(1)

    print(token)


if __name__ == "__main__":
    main()
