from starlette.responses import RedirectResponse
from dotenv import load_dotenv
import httpx
import os
from db.user import User
from fastapi import HTTPException
load_dotenv()


github_client_id = os.getenv("GITHUB_CLIENT_ID")
github_client_secret = os.getenv("GITHUB_CLIENT_SECRET")


def github_log_controller(request):

    return RedirectResponse(
        "https://github.com/login/oauth/authorize"
        f"?client_id={github_client_id}&scope=repo%20read:user",
        status_code=302,
    )


async def github_call_back_controller(code, db,user_data):



    print("github call back code" + code)

    params = {
        "client_id": github_client_id,
        "client_secret": github_client_secret,
        "code": code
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
            print("expires_in:", response_json.get("expires_in"))

        access_token = response_json.get("access_token")

        if not access_token:
            raise HTTPException(
                status_code=400,
                detail=response_json.get("error_description", "GitHub token generation failed")
            )

    except httpx.HTTPError as e:

        raise HTTPException(
            status_code=500,
            detail="GitHub token request failed"
        )

    try:

        user = db.query(User).filter(
            User.id ==  int(user_data["id"])
        ).first()

        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        user.github_access_token = access_token

        db.commit()

        return {
            "message": "GitHub connected successfully"
        }

    except Exception:
        db.rollback()
        raise