from authlib.integrations.starlette_client import OAuth
import os
from dotenv import load_dotenv
from fastapi import Request, HTTPException
from db.user import User
import jwt
from datetime import datetime, timedelta, timezone
import os
from pydantic_model.auth import token
from fastapi.responses import RedirectResponse
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request as GoogleRequest
from google.auth.exceptions import RefreshError
load_dotenv()



oauth = OAuth()

oauth.register(
    name="google",
    client_id=os.getenv("CLIENT_ID"),
    client_secret=os.getenv("CLIENT_SECRET"),
    server_metadata_url=(
        "https://accounts.google.com/.well-known/openid-configuration"
    ),
  client_kwargs={
    "scope": (
        "openid email profile "
        "https://www.googleapis.com/auth/gmail.modify "
        "https://www.googleapis.com/auth/drive "
        "https://www.googleapis.com/auth/calendar.events"

    )
},
)







SESSION_DAYS = 30

def create_access_token(data: dict):
    token_data = {**data, "exp": datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)}
    return jwt.encode(token_data, key=os.getenv("SECRET_KEY"), algorithm=os.getenv("ALGORITHM"))





async def login_fun(request):
    redirect_to = os.getenv("REDIRECT_URI")

    return await oauth.google.authorize_redirect(
    request,
    redirect_to,
     access_type="offline",
        prompt="consent"
)


async def call_back_google(request, db):

    try:
        google_token = await oauth.google.authorize_access_token(request)

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Google authentication failed=> {str(exc)}"
        ) from exc

    user_info = google_token.get("userinfo")

    if not user_info:
        raise HTTPException(
            status_code=400,
            detail="Google user information not found"
        )

    if not user_info.get("email_verified"):
        raise HTTPException(
            status_code=400,
            detail="User email not verified"
        )

    google_id = user_info.get("sub")

    try:
        user = db.query(User).filter(
            User.google_id == google_id
        ).first()

        is_new_user = False

        if not user:
            user = User(
                name=user_info.get("name"),
                email=user_info.get("email"),
                google_id=google_id,
                profile_picture=user_info.get("picture")
            )

            db.add(user)
            is_new_user = True

        # Save Gmail OAuth credentials
        user.access_token = google_token.get("access_token")

        # Google may not return refresh_token on every login.
        new_refresh_token = google_token.get("refresh_token")

        if new_refresh_token:
            user.refresh_token = new_refresh_token

        user.expires_at = google_token.get("expires_at")
        user.token_type = google_token.get("token_type")
        user.scope = google_token.get("scope")

        db.commit()
        db.refresh(user)

        app_token = create_access_token({
            "id": user.id,
            "email": user.email,
            "name": user.name
        })

        response = RedirectResponse(
    url=f'{os.getenv("FR_URL")}/auth/success',
    status_code=302
)

        # JWT cookie set
        response.set_cookie(
    key="access_token", value=app_token,
    httponly=True, secure=True, samesite="none",
    max_age=60 * 60 * 24 * SESSION_DAYS, path="/",
)

        return response

        

    except Exception as err:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"User authentication failed 2 => {err}"
        ) from err





def get_current_user(request: Request):

    token = request.cookies.get("access_token")


    if not token:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    return " available"


# --------------------------------------------------
# GOOGLE TOKEN REFRESH
# --------------------------------------------------

def get_google_creds(user, db):
    """
    Google API call se pehle is function ko call karo.
    - Access token valid hai to wahi use hota hai.
    - Expire ho gaya to refresh_token se naya token leke DB me save karta hai.
    - Refresh token hi invalid ho to 401 deta hai (frontend / par redirect kare).
    Return: google Credentials object (Gmail/Drive/Calendar build() me do).
    """

    if not user.refresh_token:
        raise HTTPException(status_code=401, detail="google_not_connected")

    # google-auth ko naive UTC datetime chahiye
    expiry = None
    if user.expires_at:
        expiry = datetime.fromtimestamp(
            float(user.expires_at), timezone.utc
        ).replace(tzinfo=None)

    creds = Credentials(
        token=user.access_token,
        refresh_token=user.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.getenv("CLIENT_ID"),
        client_secret=os.getenv("CLIENT_SECRET"),
        expiry=expiry,
    )

    if not creds.valid:
        try:
            creds.refresh(GoogleRequest())

        except RefreshError:
            # refresh token revoke/expire ho gaya, dobara login chahiye
            user.access_token = None
            user.refresh_token = None
            user.expires_at = None
            db.commit()

            raise HTTPException(status_code=401, detail="google_token_expired")

        # naya token DB me save
        user.access_token = creds.token
        if creds.expiry:
            user.expires_at = creds.expiry.replace(tzinfo=timezone.utc).timestamp()
        db.commit()

    return creds