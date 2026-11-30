import hashlib
import hmac
import os

from database import (
    create_user,
    get_user_by_email,
)


# ============================================================
# PASSWORD CONFIGURATION
# ============================================================

ITERATIONS = 200_000


# ============================================================
# EMAIL
# ============================================================

def normalize_email(email):
    """
    Normalize an email before storing or searching.

    This prevents differences such as:
        Test@Email.com
        test@email.com

    from being treated as different accounts.
    """

    if not email:
        return ""

    return email.strip().lower()


# ============================================================
# PASSWORD HASHING
# ============================================================

def hash_password(password):
    """
    Hash a password using PBKDF2-HMAC-SHA256
    with a random salt.

    Stored format:
        salt_hex:hash_hex
    """

    salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        ITERATIONS,
    )

    return (
        salt.hex()
        + ":"
        + password_hash.hex()
    )


# ============================================================
# PASSWORD VERIFICATION
# ============================================================

def verify_password(
    password,
    stored_password,
):
    """
    Compare a password with the stored PBKDF2 hash.
    """

    try:
        salt_hex, hash_hex = (
            stored_password.split(
                ":",
                1,
            )
        )

        salt = bytes.fromhex(
            salt_hex
        )

        stored_hash = bytes.fromhex(
            hash_hex
        )

        calculated_hash = (
            hashlib.pbkdf2_hmac(
                "sha256",
                password.encode(
                    "utf-8"
                ),
                salt,
                ITERATIONS,
            )
        )

        return hmac.compare_digest(
            stored_hash,
            calculated_hash,
        )

    except (
        ValueError,
        TypeError,
        AttributeError,
    ):
        return False


# ============================================================
# REGISTRATION VALIDATION
# ============================================================

def validate_registration(
    name,
    email,
    password,
):
    """
    Validate the basic account information before
    creating a new user.
    """

    clean_name = (
        name.strip()
        if name
        else ""
    )

    clean_email = normalize_email(
        email
    )

    # --------------------------------------------------------
    # NAME
    # --------------------------------------------------------

    if not clean_name:
        return (
            False,
            "Please enter your name.",
        )

    # --------------------------------------------------------
    # EMAIL
    # --------------------------------------------------------

    if not clean_email:
        return (
            False,
            "Please enter your email.",
        )

    if (
        "@" not in clean_email
        or "." not in clean_email
    ):
        return (
            False,
            "Please enter a valid email address.",
        )

    # --------------------------------------------------------
    # PASSWORD
    # --------------------------------------------------------

    if not password:
        return (
            False,
            "Please enter a password.",
        )

    if len(password) < 8:
        return (
            False,
            "Password must be at least "
            "8 characters long.",
        )

    return (
        True,
        "",
    )


# ============================================================
# REGISTER USER
# ============================================================

def register_user(
    name,
    email,
    password,
):
    """
    Create a new Voyamesh account.

    Returns:
        (True, message)
        or
        (False, message)
    """

    clean_name = (
        name.strip()
        if name
        else ""
    )

    clean_email = normalize_email(
        email
    )

    # --------------------------------------------------------
    # VALIDATE
    # --------------------------------------------------------

    valid, message = (
        validate_registration(
            clean_name,
            clean_email,
            password,
        )
    )

    if not valid:
        return (
            False,
            message,
        )

    # --------------------------------------------------------
    # CHECK EXISTING ACCOUNT
    # --------------------------------------------------------

    existing_user = (
        get_user_by_email(
            clean_email
        )
    )

    if existing_user:

        return (
            False,
            "An account with this email "
            "already exists.",
        )

    # --------------------------------------------------------
    # HASH PASSWORD
    # --------------------------------------------------------

    password_hash = (
        hash_password(
            password
        )
    )

    # --------------------------------------------------------
    # CREATE ACCOUNT
    # --------------------------------------------------------

    try:

        create_user(
            clean_name,
            clean_email,
            password_hash,
        )

        return (
            True,
            "Account created successfully.",
        )

    except Exception:

        return (
            False,
            "Unable to create the account.",
        )


# ============================================================
# LOGIN USER
# ============================================================

def login_user(
    email,
    password,
):
    """
    Authenticate a Voyamesh user.

    Returns:
        SQLite user row if successful
        None if unsuccessful
    """

    clean_email = normalize_email(
        email
    )

    if (
        not clean_email
        or not password
    ):
        return None

    # --------------------------------------------------------
    # FIND USER
    # --------------------------------------------------------

    user = get_user_by_email(
        clean_email
    )

    if not user:
        return None

    # --------------------------------------------------------
    # VERIFY PASSWORD
    # --------------------------------------------------------

    if not verify_password(
        password,
        user["password_hash"],
    ):
        return None

    return user