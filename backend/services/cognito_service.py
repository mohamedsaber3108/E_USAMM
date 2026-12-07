"""
AWS Cognito authentication service.

Validates Cognito JWT tokens and syncs users with the Django User model.
The frontend handles all Cognito interactions (sign up, verify, login, MFA,
forgot password). This backend service validates the resulting tokens and
issues local JWT cookies for subsequent API calls.
"""

import os
import json
import time
import logging
import hmac
import hashlib
import base64
from datetime import datetime, timezone as dt_timezone

import boto3
import requests
from jose import jwt, JWTError

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)
User = get_user_model()

COGNITO_REGION = os.getenv("AWS_COGNITO_REGION", os.getenv("AWS_BEDROCK_REGION", "us-east-2"))
COGNITO_USER_POOL_ID = os.getenv("AWS_COGNITO_USER_POOL_ID", "")
COGNITO_APP_CLIENT_ID = os.getenv("AWS_COGNITO_APP_CLIENT_ID", "")
COGNITO_APP_CLIENT_SECRET = os.getenv("AWS_COGNITO_APP_CLIENT_SECRET", "")

_jwks_cache = {"keys": None, "fetched_at": 0}
JWKS_CACHE_TTL = 3600


def _get_secret_hash(username: str) -> str:
    """Compute SecretHash for Cognito calls when app client has a secret."""
    if not COGNITO_APP_CLIENT_SECRET:
        return ""
    msg = username + COGNITO_APP_CLIENT_ID
    dig = hmac.new(
        COGNITO_APP_CLIENT_SECRET.encode("utf-8"),
        msg.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    return base64.b64encode(dig).decode("utf-8")


def _get_cognito_client():
    return boto3.client(
        "cognito-idp",
        region_name=COGNITO_REGION,
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", ""),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", ""),
    )


def _get_jwks():
    """Fetch and cache Cognito JWKS (JSON Web Key Set)."""
    now = time.time()
    if _jwks_cache["keys"] and (now - _jwks_cache["fetched_at"]) < JWKS_CACHE_TTL:
        return _jwks_cache["keys"]

    jwks_url = (
        f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/"
        f"{COGNITO_USER_POOL_ID}/.well-known/jwks.json"
    )
    resp = requests.get(jwks_url, timeout=10)
    resp.raise_for_status()
    keys = resp.json()["keys"]
    _jwks_cache["keys"] = keys
    _jwks_cache["fetched_at"] = now
    return keys


def validate_cognito_token(id_token: str) -> dict:
    """
    Validate a Cognito ID token and return its claims.

    Raises ValueError on invalid token.
    """
    if not COGNITO_USER_POOL_ID or not COGNITO_APP_CLIENT_ID:
        raise ValueError("Cognito is not configured (missing POOL_ID or CLIENT_ID)")

    try:
        headers = jwt.get_unverified_headers(id_token)
        kid = headers.get("kid")
    except JWTError as e:
        raise ValueError(f"Invalid token header: {e}")

    jwks = _get_jwks()
    key = next((k for k in jwks if k["kid"] == kid), None)
    if not key:
        _jwks_cache["keys"] = None
        jwks = _get_jwks()
        key = next((k for k in jwks if k["kid"] == kid), None)
        if not key:
            raise ValueError("Token signed with unknown key")

    issuer = f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/{COGNITO_USER_POOL_ID}"

    try:
        claims = jwt.decode(
            id_token,
            key,
            algorithms=["RS256"],
            audience=COGNITO_APP_CLIENT_ID,
            issuer=issuer,
        )
    except JWTError as e:
        raise ValueError(f"Token validation failed: {e}")

    if claims.get("token_use") != "id":
        raise ValueError("Not an ID token")

    # The login and MFA views match the local row by email, so the email must be
    # verified. Cognito may send a bool or the string "true"; missing or false is refused.
    # Turn off with COGNITO_REQUIRE_EMAIL_VERIFIED=false only after the pre-deploy check.
    if getattr(settings, "COGNITO_REQUIRE_EMAIL_VERIFIED", True) and \
            claims.get("email_verified") not in (True, "true", "True"):
        raise EmailNotVerified("Email is not verified.")

    return claims


class EmailNotVerified(ValueError):
    """The ID token email_verified claim is missing or false."""


class AgeConfirmationRequired(Exception):
    """A NEW local account needs age_confirmed=true (18+ only)."""


def cognito_user_create_date(username: str):
    """Cognito UserCreateDate via admin_get_user (needs cognito-idp:AdminGetUser).
    The ID token has no creation time (auth_time is the last sign-in), so it is not used."""
    client = _get_cognito_client()
    return client.admin_get_user(UserPoolId=COGNITO_USER_POOL_ID, Username=username)["UserCreateDate"]


def _created_before_age_gate(claims: dict, email: str) -> bool:
    """True only when the Cognito account is older than AGE_GATE_EFFECTIVE_AT.
    Any doubt (unset or bad cutoff, Cognito read error) returns False = fail closed."""
    raw = getattr(settings, "AGE_GATE_EFFECTIVE_AT", "") or ""
    try:
        cutoff = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
        if cutoff.tzinfo is None:
            cutoff = cutoff.replace(tzinfo=dt_timezone.utc)
    except ValueError:
        logger.warning("AGE_GATE_EFFECTIVE_AT is unset or not ISO 8601: first-sync fails closed")
        return False
    try:
        created = cognito_user_create_date(claims.get("cognito:username") or email)
        if created.tzinfo is None:
            created = created.replace(tzinfo=dt_timezone.utc)
        return created < cutoff
    except Exception as e:
        logger.error("Cognito UserCreateDate read failed (%s): first-sync fails closed", type(e).__name__)
        return False


def get_or_create_user_from_cognito(claims: dict, age_confirmed: bool = False, create_only: bool = False) -> User:
    """
    Find or create a Django User from Cognito ID token claims.
    Syncs name and email on each login.

    18+: an existing row logs in as before and age_confirmed_at is never changed.
    A missing row is created when age_confirmed is True (stamped) or the Cognito
    account pre-dates the gate (not stamped); else AgeConfirmationRequired.
    """
    email = claims.get("email", "")
    if not email:
        raise ValueError("Cognito token missing email claim")

    cognito_sub = claims.get("sub", "")
    first_name = claims.get("given_name", "")
    last_name = claims.get("family_name", "")

    user = User.objects.filter(email=email).first()
    if user is None:
        # No local row does NOT prove an old account: the app client is public
        # (direct SignUp skips our register view) and a local create can fail
        # after sign_up. So with no flag, only a Cognito account created before
        # AGE_GATE_EFFECTIVE_AT gets in (age left null). Unset cutoff or a failed
        # Cognito read fails closed. User + Profile are created in one transaction.
        if not age_confirmed and not _created_before_age_gate(claims, email):
            raise AgeConfirmationRequired()
        with transaction.atomic():
            user = User.objects.create_user(email=email, password=None, first_name=first_name, last_name=last_name)
            if age_confirmed:
                user.profile.age_confirmed_at = timezone.now()
                user.profile.save(update_fields=["age_confirmed_at"])
        return user

    if create_only:
        # Register path: the email is not verified yet, so an existing row is
        # left untouched (no name sync, no stamp change).
        return user

    changed = False
    if first_name and user.first_name != first_name:
        user.first_name = first_name
        changed = True
    if last_name and user.last_name != last_name:
        user.last_name = last_name
        changed = True
    if changed:
        user.save(update_fields=["first_name", "last_name"])

    return user


def cognito_sign_up(email: str, password: str, first_name: str, last_name: str) -> dict:
    """
    Register a user in the Cognito User Pool.
    Returns the Cognito response (includes UserSub, CodeDeliveryDetails).
    """
    client = _get_cognito_client()
    kwargs = {
        "ClientId": COGNITO_APP_CLIENT_ID,
        "Username": email,
        "Password": password,
        "UserAttributes": [
            {"Name": "email", "Value": email},
            {"Name": "given_name", "Value": first_name},
            {"Name": "family_name", "Value": last_name},
        ],
    }
    secret_hash = _get_secret_hash(email)
    if secret_hash:
        kwargs["SecretHash"] = secret_hash

    return client.sign_up(**kwargs)


def cognito_confirm_sign_up(email: str, confirmation_code: str) -> dict:
    """Confirm sign up with the verification code sent to email."""
    client = _get_cognito_client()
    kwargs = {
        "ClientId": COGNITO_APP_CLIENT_ID,
        "Username": email,
        "ConfirmationCode": confirmation_code,
    }
    secret_hash = _get_secret_hash(email)
    if secret_hash:
        kwargs["SecretHash"] = secret_hash

    return client.confirm_sign_up(**kwargs)


def cognito_resend_confirmation_code(email: str) -> dict:
    """Resend the email verification code."""
    client = _get_cognito_client()
    kwargs = {
        "ClientId": COGNITO_APP_CLIENT_ID,
        "Username": email,
    }
    secret_hash = _get_secret_hash(email)
    if secret_hash:
        kwargs["SecretHash"] = secret_hash

    return client.resend_confirmation_code(**kwargs)


def cognito_initiate_auth(email: str, password: str) -> dict:
    """
    Authenticate with Cognito using USER_PASSWORD_AUTH flow.
    Returns tokens on success, or a challenge (MFA) that needs resolution.
    """
    client = _get_cognito_client()
    auth_params = {
        "USERNAME": email,
        "PASSWORD": password,
    }
    secret_hash = _get_secret_hash(email)
    if secret_hash:
        auth_params["SECRET_HASH"] = secret_hash

    return client.initiate_auth(
        ClientId=COGNITO_APP_CLIENT_ID,
        AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters=auth_params,
    )


def cognito_respond_to_mfa_challenge(
    session: str, mfa_code: str, email: str,
    challenge_name: str = "SMS_MFA",
) -> dict:
    """Respond to an MFA challenge from Cognito."""
    client = _get_cognito_client()
    challenge_responses = {
        "USERNAME": email,
        "SMS_MFA_CODE" if challenge_name == "SMS_MFA" else "SOFTWARE_TOKEN_MFA_CODE": mfa_code,
    }
    secret_hash = _get_secret_hash(email)
    if secret_hash:
        challenge_responses["SECRET_HASH"] = secret_hash

    return client.respond_to_auth_challenge(
        ClientId=COGNITO_APP_CLIENT_ID,
        ChallengeName=challenge_name,
        Session=session,
        ChallengeResponses=challenge_responses,
    )


def cognito_forgot_password(email: str) -> dict:
    """Initiate forgot password flow — Cognito sends code via SES/SNS."""
    client = _get_cognito_client()
    kwargs = {
        "ClientId": COGNITO_APP_CLIENT_ID,
        "Username": email,
    }
    secret_hash = _get_secret_hash(email)
    if secret_hash:
        kwargs["SecretHash"] = secret_hash

    return client.forgot_password(**kwargs)


def cognito_confirm_forgot_password(
    email: str, confirmation_code: str, new_password: str,
) -> dict:
    """Confirm forgot password with the code and new password."""
    client = _get_cognito_client()
    kwargs = {
        "ClientId": COGNITO_APP_CLIENT_ID,
        "Username": email,
        "ConfirmationCode": confirmation_code,
        "Password": new_password,
    }
    secret_hash = _get_secret_hash(email)
    if secret_hash:
        kwargs["SecretHash"] = secret_hash

    return client.confirm_forgot_password(**kwargs)


def cognito_change_password(access_token: str, old_password: str, new_password: str) -> dict:
    """Change password for authenticated user."""
    client = _get_cognito_client()
    return client.change_password(
        PreviousPassword=old_password,
        ProposedPassword=new_password,
        AccessToken=access_token,
    )


def cognito_global_sign_out(access_token: str) -> dict:
    """Sign out user from all devices (invalidates all refresh tokens)."""
    client = _get_cognito_client()
    return client.global_sign_out(AccessToken=access_token)
