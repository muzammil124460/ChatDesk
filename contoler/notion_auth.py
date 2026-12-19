import os
from urllib.parse import urlencode

import httpx
from dotenv import load_dotenv
from fastapi import HTTPException
from starlette.responses import RedirectResponse

from db.user import User

load_dotenv()

NOTION_CLIENT_ID = os.getenv("NOTION_CLIENT_ID")
NOTION_CLIENT_SECRET = os.getenv("NOTION_CLIENT_SECRET")
NOTION_REDIRECT_URI = os.getenv("NOTION_REDIRECT_URI")

TOKEN_URL = "https://api.notion.com/v1/oauth/token"
frontend_url = os.getenv("FR_URL")


def notion_login_controller(state: str):
    params = {
        "client_id": NOTION_CLIENT_ID,
        "response_type": "code",
        "owner": "user",
        "redirect_uri": NOTION_REDIRECT_URI,
        "state": state,
    }
    url = "https://api.notion.com/v1/oauth/authorize?" + urlencode(params)
    return RedirectResponse(url, status_code=302)


async def notion_callback_controller(code, db, user_data):
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                TOKEN_URL,
                auth=(NOTION_CLIENT_ID, NOTION_CLIENT_SECRET),
                json={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": NOTION_REDIRECT_URI,
                },
            )
            response.raise_for_status()
            token_data = response.json()

            
    except httpx.HTTPError:
        raise HTTPException(500, "Notion token exchange failed")

    access_token = token_data.get("access_token")


    if not access_token:
        raise HTTPException(400, "Notion access token not received")

    user = db.query(User).filter(User.id == int(user_data["id"])).first()

    if not user:
        raise HTTPException(404, "ChatDesk user not found")

    user.notion_access_token = access_token
    user.notion_refresh_token = token_data.get("refresh_token")
    user.notion_workspace_id = token_data.get("workspace_id")
    user.notion_workspace_name = token_data.get("workspace_name")
    db.commit()

    return RedirectResponse(
                url=f"{frontend_url}/auth/success",
                status_code=302
            )


async def get_notion_token(user, db):
    """Token check karta hai, 401 aaye to refresh karta hai."""
    async with httpx.AsyncClient(timeout=30) as client:
        check = await client.get(
            "https://api.notion.com/v1/users/me",
            headers={
                "Authorization": f"Bearer {user.notion_access_token}",
                "Notion-Version": "2026-03-11",
            },
        )

        if check.status_code != 401 or not user.notion_refresh_token:
            return user.notion_access_token

        response = await client.post(
            TOKEN_URL,
            auth=(NOTION_CLIENT_ID, NOTION_CLIENT_SECRET),
            json={
                "grant_type": "refresh_token",
                "refresh_token": user.notion_refresh_token,
            },
        )
        response.raise_for_status()
        data = response.json()

    user.notion_access_token = data["access_token"]
    user.notion_refresh_token = data["refresh_token"]
    db.commit()
    return data["access_token"]


def notion_logout_controller(db, user_data):
    user = db.query(User).filter(User.id == int(user_data["id"])).first()
    if not user:
        raise HTTPException(404, "ChatDesk user not found")

    user.notion_access_token = None
    user.notion_refresh_token = None
    user.notion_workspace_id = None
    user.notion_workspace_name = None
    db.commit()

    return {"connected": False}