import re
from werkzeug.security import check_password_hash

# Validate username: letters, numbers, underscores only
def is_valid_username(username: str) -> bool:
    return bool(re.fullmatch(r'^[A-Za-z0-9_]+$', username))

# Validate email format
def is_valid_email(email: str) -> bool:
    return bool(re.fullmatch(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', email))

# Check password strength: >=8 chars, upper, lower, number, special char
def is_strong_password(password: str) -> bool:
    return bool(re.fullmatch(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$', password))

# Verify password hash
def verify_password(stored_hash: str, password: str) -> bool:
    return check_password_hash(stored_hash, password)
