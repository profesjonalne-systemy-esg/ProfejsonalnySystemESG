import bcrypt

# bcrypt uwzględnia tylko pierwsze 72 bajty hasła (dłuższych nie przyjmuje rejestracja)
MAX_BYTES = 72


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    data = password.encode()
    if len(data) > MAX_BYTES:
        return False
    try:
        return bcrypt.checkpw(data, password_hash.encode())
    except ValueError:  # uszkodzony hash w bazie
        return False


# Hash porównywany przy logowaniu na nieistniejące konto, żeby czas odpowiedzi
# nie zdradzał, czy konto o danym adresie istnieje.
DUMMY_HASH = hash_password("konto-ktorego-nie-ma-1")
