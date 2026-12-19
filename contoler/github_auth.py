from dotenv import load_dotenv
import httpx
import os

from urllib.parse import urlencode
from fastapi import HTTPException
from fastapi.responses import RedirectResponse
from db.user import User

load_dotenv()

github_client_id = os.getenv("GITHUB_CLIENT_ID")
github_client_secret = os.getenv("GITHUB_CLIENT_SECRET")
github_redirect_uri = os.getenv("GITHUB_REDIRECT_URI")
frontend_url = os.getenv("FR_URL")


# 1. Start GitHub OAuth
def github_log_controller(request):

    params = {
        "client_id": github_client_id,
        "scope": "repo read:user user:email",
        "redirect_uri": github_redirect_uri,
    }

    github_url = (
        "https://github.com/login/oauth/authorize?"
        + urlencode(params)
    )

    return RedirectResponse(github_url, status_code=302)


# 2. GitHub callback
async def github_call_back_controller(code, db, user_data):

    if not code:
        raise HTTPException(
            status_code=400,
            detail="GitHub authorization code missing"
        )

    params = {
        "client_id": github_client_id,
        "client_secret": github_client_secret,
        "code": code,
        "redirect_uri": github_redirect_uri,
    }

    headers = {
        "Accept": "application/json"
    }

    try:
        async with httpx.AsyncClient() as client:

            response = await client.post(
                "https://github.com/login/oauth/access_token",
                data=params,
                headers=headers
            )

            response.raise_for_status()
            response_json = response.json()

        access_token = response_json.get("access_token")

        if not access_token:
            raise HTTPException(
                status_code=400,
                detail=response_json.get(
                    "error_description",
                    "GitHub token generation failed"
                )
            )

    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=500,
            detail="GitHub token request failed"
        ) from e

    try:
        user = db.query(User).filter(
            User.id == int(user_data["id"])
        ).first()

        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        user.github_access_token = access_token

        db.commit()

        return RedirectResponse(
            url=f"{frontend_url}/auth/success",
            status_code=302
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save GitHub connection"
        ) from e