import bcrypt

def hash_password(password: str):
    """
    Принимает чистый пароль, генерирует соль и возвращает хеш.
    """
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt)

def check_password(password: str, hashed_password) -> bool:
    """
    Проверяет, подходит ли введенный пароль к хешу из базы.
    """
    if not hashed_password:
        return False
    try:
        # Библиотека сама достанет соль из хеша и проверит совпадение
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password)
    except Exception:
        return False