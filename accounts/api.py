"""Endpoint autentikasi.

POST /api/auth/login : periksa username dan password, kembalikan JWT.
GET  /api/auth/me    : identitas pengguna dari token (dilindungi jwt_auth).
"""

from django.contrib.auth import authenticate
from ninja import Router, Schema

from accounts.auth import jwt_auth
from accounts.security import create_access_token

router = Router(tags=["Authentication"])


class LoginIn(Schema):
    username: str
    password: str


@router.post("/login", response={200: dict, 401: dict})
def login(request, payload: LoginIn):
    user = authenticate(
        username=payload.username, password=payload.password
    )
    if user is None or not user.is_active:
        return 401, {"detail": "Invalid credentials"}
    return 200, {
        "access_token": create_access_token(user),
        "token_type": "bearer",
    }


@router.get("/me", auth=jwt_auth)
def me(request):
    user = request.auth
    return {
        "id": user.pk,
        "username": user.username,
        "role": user.role,
    }
