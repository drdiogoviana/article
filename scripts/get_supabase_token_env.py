#!/usr/bin/env python3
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


def main():
    if len(sys.argv) < 3:
        print("usage: get_supabase_token_env.py <EMAIL_ENV> <PASSWORD_ENV>", file=sys.stderr)
        sys.exit(2)

    email_env = sys.argv[1]
    password_env = sys.argv[2]

    supabase_url = _get_env_value("SUPABASE_URL").rstrip("/")
    anon_key = _get_env_value("SUPABASE_ANON_KEY")

    if not supabase_url or not anon_key:
        print("Erro: SUPABASE_URL ou SUPABASE_ANON_KEY nao definidos.", file=sys.stderr)
        sys.exit(1)

    email = _get_env_value(email_env)
    password = _get_env_value(password_env)

    if not email or not password:
        print(f"Erro: {email_env} ou {password_env} nao definidos.", file=sys.stderr)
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
