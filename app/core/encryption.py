from cryptography.fernet import Fernet
import os

FERNET_SECRET = os.getenv("FERNET_SECRET")

fernet = Fernet(FERNET_SECRET)


def encrypt_value(value: str) -> str:
    return fernet.encrypt(value.encode()).decode()


def decrypt_value(value: str) -> str:
    return fernet.decrypt(value.encode()).decode()
