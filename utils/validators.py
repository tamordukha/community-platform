import string
import magic
from config import Config

def is_valid_tag(tag):
    if not tag or len(tag) < 3 or len(tag) > 20:
        return False

    if tag[0] in string.digits:
        return False

    return all(char in string.ascii_lowercase + string.digits + "_" for char in tag)


def is_valid_username(username):
    if not username or len(username) < 2 or len(username) > 40:
        return False

    return True


def is_valid_password(password):
    if not password or len(password) < 6 or len(password) > 128:
        return False

    return any(char in string.ascii_uppercase + string.digits for char in password)


def is_valid_email(email):
    if not email or not "@" in email:
        return False

    local_part, domen = email.split("@", 1)

    if not (6 <= len(local_part.replace(".", "")) <= 64):
        return False

    if "." in (local_part[0], local_part[-1]) or ".." in local_part:
        return False

    if domen != "gmail.com":
        return False

    return all(char in string.ascii_letters + string.digits + "." for char in local_part)
    

def is_valid_bio(bio):
    if len(bio) > Config.BIO_MAX_LENGTH:
        return False

    return True


def validate_image(file):
    filename = file.filename
    
    # Проверка расширения
    if '.' not in filename:
        return False
    
    ext = filename.rsplit('.', 1)[1].lower()
    if ext not in Config.ALLOWED_IMAGE_TYPES:
        return False
    
    # Проверка MIME
    file_head = file.read(2048)
    file.seek(0)
    
    mime_detector = magic.Magic(mime=True)
    real_mime = mime_detector.from_buffer(file_head)
    
    if real_mime not in Config.ALLOWED_MIME_TYPES:
        return False
    
    return True


def is_valid_reason(reason):
    if not reason or len(reason)<4 or len(reason)>200:
        return False

    return True


def is_valid_duration(duration):
    if not duration or len(duration) < 2:
        return False
    
    if not duration[:-1].isdigit():
        return False
    
    if duration[-1] not in ("h", "d"):
        return False
    
    return True