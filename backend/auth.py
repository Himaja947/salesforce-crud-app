import os
import secrets
import hashlib
import base64
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from session import session_data


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# ============================================================
# CONFIGURATION
# ============================================================

CLIENT_ID = os.getenv("SALESFORCE_CLIENT_ID")
CLIENT_SECRET = os.getenv("SALESFORCE_CLIENT_SECRET")

REDIRECT_URI = os.getenv(
    "SALESFORCE_REDIRECT_URI",
    "http://127.0.0.1:8000/auth/callback"
)

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://127.0.0.1:5500/frontend/index.html"
)

SALESFORCE_AUTH_URL = os.getenv(
    "SALESFORCE_AUTH_URL",
    "https://login.salesforce.com/services/oauth2/authorize"
)

SALESFORCE_TOKEN_URL = os.getenv(
    "SALESFORCE_TOKEN_URL",
    "https://login.salesforce.com/services/oauth2/token"
)

SALESFORCE_REVOKE_URL = (
    "https://login.salesforce.com/services/oauth2/revoke"
)


# ============================================================
# OAUTH STATE
# ============================================================

oauth_state = None


# ============================================================
# CONFIG CHECK
# ============================================================

def check_config():

    if not CLIENT_ID:
        raise HTTPException(
            status_code=500,
            detail="SALESFORCE_CLIENT_ID is missing"
        )

    if not CLIENT_SECRET:
        raise HTTPException(
            status_code=500,
            detail="SALESFORCE_CLIENT_SECRET is missing"
        )


# ============================================================
# CREATE PKCE CODE VERIFIER
# ============================================================

def create_code_verifier():

    return secrets.token_urlsafe(64)


# ============================================================
# CREATE PKCE CODE CHALLENGE
# ============================================================

def create_code_challenge(code_verifier):

    digest = hashlib.sha256(
        code_verifier.encode("utf-8")
    ).digest()

    challenge = base64.urlsafe_b64encode(
        digest
    ).decode("utf-8")

    # Remove "=" padding
    challenge = challenge.rstrip("=")

    return challenge


# ============================================================
# LOGIN
# ============================================================

@router.get("/login")
def login():

    global oauth_state

    check_config()

    # --------------------------------------------------------
    # Generate state
    # --------------------------------------------------------

    oauth_state = secrets.token_urlsafe(32)


    # --------------------------------------------------------
    # Generate PKCE verifier
    # --------------------------------------------------------

    code_verifier = create_code_verifier()


    # --------------------------------------------------------
    # Generate PKCE challenge
    # --------------------------------------------------------

    code_challenge = create_code_challenge(
        code_verifier
    )


    # --------------------------------------------------------
    # SAVE PKCE VERIFIER
    # --------------------------------------------------------

    session_data["oauth_code_verifier"] = (
        code_verifier
    )


    # --------------------------------------------------------
    # Salesforce OAuth parameters
    # --------------------------------------------------------

    params = {

        "response_type": "code",

        "client_id":
            CLIENT_ID,

        "redirect_uri":
            REDIRECT_URI,

        "state":
            oauth_state,

        # PKCE
        "code_challenge":
            code_challenge,

        "code_challenge_method":
            "S256"
    }


    # --------------------------------------------------------
    # Create Salesforce login URL
    # --------------------------------------------------------

    login_url = (
        SALESFORCE_AUTH_URL
        + "?"
        + urlencode(params)
    )


    print(
        "Redirecting to Salesforce OAuth..."
    )

    print(
        "PKCE enabled: True"
    )

    return RedirectResponse(
        url=login_url,
        status_code=307
    )


# ============================================================
# CALLBACK
# ============================================================

@router.get("/callback")
def callback(
    code: str = None,
    state: str = None,
    error: str = None,
    error_description: str = None
):

    global oauth_state


    # ========================================================
    # HANDLE SALESFORCE ERROR
    # ========================================================

    if error:

        print(
            "Salesforce OAuth error:",
            error,
            error_description
        )

        return RedirectResponse(
            url=(
                f"{FRONTEND_URL}"
                "?login=failed"
            ),
            status_code=307
        )


    # ========================================================
    # CHECK AUTHORIZATION CODE
    # ========================================================

    if not code:

        return RedirectResponse(
            url=(
                f"{FRONTEND_URL}"
                "?login=failed"
            ),
            status_code=307
        )


    # ========================================================
    # CHECK STATE
    # ========================================================

    if oauth_state:

        if state != oauth_state:

            raise HTTPException(
                status_code=400,
                detail="Invalid OAuth state"
            )


    # State can only be used once
    oauth_state = None


    # ========================================================
    # GET PKCE VERIFIER
    # ========================================================

    code_verifier = session_data.get(
        "oauth_code_verifier"
    )


    if not code_verifier:

        raise HTTPException(
            status_code=400,
            detail="PKCE code verifier missing"
        )


    # ========================================================
    # TOKEN REQUEST
    # ========================================================

    payload = {

        "grant_type":
            "authorization_code",

        "client_id":
            CLIENT_ID,

        "client_secret":
            CLIENT_SECRET,

        "redirect_uri":
            REDIRECT_URI,

        "code":
            code,

        # PKCE
        "code_verifier":
            code_verifier
    }


    try:

        response = requests.post(
            SALESFORCE_TOKEN_URL,
            data=payload,
            timeout=30
        )

    except requests.RequestException as exc:

        print(
            "Token request failed:",
            exc
        )

        return RedirectResponse(
            url=(
                f"{FRONTEND_URL}"
                "?login=failed"
            ),
            status_code=307
        )


    # ========================================================
    # TOKEN REQUEST FAILED
    # ========================================================

    if response.status_code != 200:

        print(
            "Salesforce token error:"
        )

        print(
            response.text
        )

        return RedirectResponse(
            url=(
                f"{FRONTEND_URL}"
                "?login=failed"
            ),
            status_code=307
        )


    # ========================================================
    # READ TOKEN RESPONSE
    # ========================================================

    try:

        token_data = response.json()

    except ValueError:

        raise HTTPException(
            status_code=500,
            detail="Invalid Salesforce token response"
        )


    # ========================================================
    # GET TOKEN VALUES
    # ========================================================

    access_token = token_data.get(
        "access_token"
    )

    refresh_token = token_data.get(
        "refresh_token"
    )

    instance_url = token_data.get(
        "instance_url"
    )

    token_type = token_data.get(
        "token_type",
        "Bearer"
    )


    # ========================================================
    # CHECK REQUIRED VALUES
    # ========================================================

    if not access_token:

        print(
            "Access token missing:"
        )

        print(
            token_data
        )

        raise HTTPException(
            status_code=500,
            detail="Salesforce access token missing"
        )


    if not instance_url:

        raise HTTPException(
            status_code=500,
            detail="Salesforce instance URL missing"
        )


    # ========================================================
    # SAVE SESSION
    # ========================================================

    session_data["access_token"] = (
        access_token
    )

    session_data["refresh_token"] = (
        refresh_token
    )

    session_data["instance_url"] = (
        instance_url
    )

    session_data["token_type"] = (
        token_type
    )

    session_data["issued_at"] = (
        token_data.get("issued_at")
    )

    session_data["signature"] = (
        token_data.get("signature")
    )


    # ========================================================
    # REMOVE PKCE VERIFIER
    # ========================================================

    session_data.pop(
        "oauth_code_verifier",
        None
    )


    # ========================================================
    # SUCCESS
    # ========================================================

    print(
        "===================================="
    )

    print(
        "Salesforce OAuth successful"
    )

    print(
        "Instance URL:",
        instance_url
    )

    print(
        "Access Token:",
        bool(access_token)
    )

    print(
        "Refresh Token:",
        bool(refresh_token)
    )

    print(
        "===================================="
    )


    # ========================================================
    # REDIRECT TO FRONTEND
    # ========================================================

    return RedirectResponse(
        url=(
            f"{FRONTEND_URL}"
            "?login=success"
        ),
        status_code=307
    )


# ============================================================
# AUTH STATUS
# ============================================================

@router.get("/status")
def auth_status():

    access_token = session_data.get(
        "access_token"
    )

    refresh_token = session_data.get(
        "refresh_token"
    )

    instance_url = session_data.get(
        "instance_url"
    )


    logged_in = bool(
        access_token
        and instance_url
    )


    return {

        "logged_in":
            logged_in,

        "has_access_token":
            bool(access_token),

        "has_instance_url":
            bool(instance_url),

        "has_refresh_token":
            bool(refresh_token),

        "instance_url":
            instance_url
    }


# ============================================================
# LOGOUT
# ============================================================

@router.get("/logout")
def logout():

    access_token = session_data.get(
        "access_token"
    )


    # ========================================================
    # REVOKE SALESFORCE TOKEN
    # ========================================================

    if access_token:

        try:

            requests.post(
                SALESFORCE_REVOKE_URL,
                params={
                    "token": access_token
                },
                timeout=10
            )

        except requests.RequestException as exc:

            print(
                "Token revoke failed:",
                exc
            )


    # ========================================================
    # CLEAR SESSION
    # ========================================================

    session_data.clear()


    # Clear OAuth state
    global oauth_state
    oauth_state = None


    print(
        "Salesforce session cleared"
    )


    # ========================================================
    # REDIRECT TO LOGIN PAGE
    # ========================================================

    return RedirectResponse(
        url=(
            f"{FRONTEND_URL}"
            "?logout=success"
        ),
        status_code=307
    )