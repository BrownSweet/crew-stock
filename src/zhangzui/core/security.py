from hashlib import sha256
from secrets import token_urlsafe

from cryptography.fernet import Fernet
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
COOKIE = "zhangzui_session"
REQUEST_HEADER = "x-requested-with"
REQUEST_HEADER_VALUE = "zhangzui"


def token_hash(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def new_token() -> str:
    return token_urlsafe(32)


def cipher(settings) -> Fernet:
    return Fernet(settings.app_secret_key.get_secret_value().encode())
