
import os
import httpx

from dotenv import load_dotenv
from urllib.parse import urlencode
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from starlette.responses import RedirectResponse
from fastapi import HTTPException

from db.user import User

load_dotenv()

NOTION_CLIENT_ID = os.getenv("NOTION_CLIENT_ID")
NOTION_CLIENT_SECRET = os.getenv("NOTION_CLIENT_SECRET")
NOTION_REDIRECT_URI = os.getenv("NOTION_REDIRECT_URI")
SECRET_KEY = os.getenv("SECRET_KEY")




def notion_login_controller():

    # Signed state contains authenticated ChatDesk user ID

    params = {
        "client_id": NOTION_CLIENT_ID,
        "response_type": "code",
        "owner": "user",
        "redirect_uri": NOTION_REDIRECT_URI,
    }

    url = (
        "https://api.notion.com/v1/oauth/authorize?"
        + urlencode(params)
    )

    return RedirectResponse(url, status_code=302)


async def notion_callback_controller(code, db ):

    print("user id founded here -<","and code also ",code)

  

    try:
        async with httpx.AsyncClient(timeout=30) as client:

            response = await client.post(
                "https://api.notion.com/v1/oauth/token",
                auth=(
                    NOTION_CLIENT_ID,
                    NOTION_CLIENT_SECRET
                ),
                json={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": NOTION_REDIRECT_URI
                },
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json"
                }
            )

            response.raise_for_status()
            token_data = response.json()

        access_token = token_data.get("access_token")

        if not access_token:
            raise HTTPException(
                status_code=400,
                detail="Notion access token not received"
            )

        # Save token in database
        user = db.query(User).filter(
            User.id == "1"
        ).first()

        if not user:
            raise HTTPException(
                status_code=404,
                detail="ChatDesk user not found"
            )

        user.notion_access_token = access_token
        user.notion_workspace_id = token_data.get("workspace_id")
        user.notion_workspace_name = token_data.get("workspace_name")

        db.commit()

        return {
            "message": "Notion connected successfully",
            "workspace": user.notion_workspace_name
        }

    except httpx.HTTPError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Notion token exchange failed"
        )

    except Exception:
        db.rollback()
        raise
