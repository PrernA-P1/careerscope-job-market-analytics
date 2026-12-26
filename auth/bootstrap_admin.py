"""Secure CLI bootstrap for the CareerScope Super Admin account.

Reads credentials from environment variables (`CAREERSCOPE_ADMIN_USERNAME` and
`CAREERSCOPE_ADMIN_TEMP_PASSWORD`), `.streamlit/secrets.toml`, or an interactive
hidden prompt. No plaintext password is stored in source code.

Usage:
    python -m auth.bootstrap_admin
"""
import getpass
import os
from pathlib import Path
import tomllib
from config import DB, ROOT
from auth.auth_service import bootstrap_admin_account


def _load_secrets() -> dict:
    secrets_path = ROOT / '.streamlit' / 'secrets.toml'
    if not secrets_path.is_file():
        return {}
    try:
        with secrets_path.open('rb') as f:
            return tomllib.load(f)
    except Exception:
        return {}


def main(db_path: Path = DB) -> None:
    secrets = _load_secrets()
    username = os.getenv('CAREERSCOPE_ADMIN_USERNAME') or secrets.get('CAREERSCOPE_ADMIN_USERNAME') or 'prerna'
    temp_password = os.getenv('CAREERSCOPE_ADMIN_TEMP_PASSWORD') or secrets.get('CAREERSCOPE_ADMIN_TEMP_PASSWORD')
    if not temp_password:
        temp_password = getpass.getpass(f'Enter temporary password for Super Admin "{username}": ')
    admin = bootstrap_admin_account(username, temp_password, path=db_path)
    print(f"Super Admin ready: username='{admin['username']}', role='{admin['role']}', "
          f"must_change_password={bool(admin['must_change_password'])}")


if __name__ == '__main__':
    main()
