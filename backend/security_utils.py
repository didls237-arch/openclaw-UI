#!/usr/bin/env python3
"""Security helper utilities for Star Office backend.

Production detection and validation for Flask secret and passwords.
"""

from __future__ import annotations

import os


def is_production_mode() -> bool:
    """Return True if STAR_OFFICE_ENV or FLASK_ENV is prod/production."""
    env = (os.getenv("STAR_OFFICE_ENV") or os.getenv("FLASK_ENV") or "").strip().lower()
    return env in {"prod", "production"}


def is_strong_secret(secret: str) -> bool:
    """Return True if secret is at least 24 chars and does not contain weak markers."""
    if not secret:
        return False
    secret = secret.strip()
    if len(secret) < 24:
        return False
    weak_markers = {"change-me", "dev", "example", "test", "default", "password"}
    low = secret.lower()
    return not any(m in low for m in weak_markers)


def is_strong_drawer_pass(pwd: str) -> bool:
    """Return True if password is not default 1234 and has at least 8 characters."""
    if not pwd:
        return False
    pwd = pwd.strip()
    if pwd == "1234":
        return False
    return len(pwd) >= 8


def is_strong_login_password(password: str) -> bool:
    """Return True for a non-default admin password with mixed character classes."""
    if not password:
        return False
    password = password.strip()
    if len(password) < 10:
        return False
    weak_markers = {"change-me", "password", "admin", "default", "star-office"}
    low = password.lower()
    if any(marker in low for marker in weak_markers):
        return False
    has_alpha = any(ch.isalpha() for ch in password)
    has_digit = any(ch.isdigit() for ch in password)
    has_symbol = any(not ch.isalnum() for ch in password)
    return has_alpha and has_digit and has_symbol
