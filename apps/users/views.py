from drf_spectacular.utils import OpenApiExample, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken


class LogoutView(APIView):
    """Blacklist the provided refresh token to invalidate the session."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["auth"],
        summary="Log out (blacklist refresh token)",
        description=(
            "Invalidates the given refresh token so it can no longer be used "
            "to obtain new access tokens. The client should discard both "
            "tokens after a successful logout."
        ),
        request={
            "application/json": {
                "type": "object",
                "required": ["refresh"],
                "properties": {
                    "refresh": {
                        "type": "string",
                        "description": "Refresh token issued at login or refresh.",
                    }
                },
            }
        },
        responses={
            status.HTTP_205_RESET_CONTENT: {
                "type": "object",
                "properties": {"detail": {"type": "string"}},
                "example": {"detail": "Successfully logged out."},
            },
            status.HTTP_400_BAD_REQUEST: {
                "type": "object",
                "properties": {"detail": {"type": "string"}},
                "examples": {
                    "missing_refresh": {
                        "value": {"detail": 'Field "refresh" is required.'}
                    },
                    "invalid_token": {
                        "value": {
                            "detail": "Token is invalid or already blacklisted."
                        }
                    },
                },
            },
            status.HTTP_401_UNAUTHORIZED: {
                "type": "object",
                "properties": {"detail": {"type": "string"}},
                "example": {"detail": "Given token not valid for any token type"},
            },
        },
        examples=[
            OpenApiExample(
                "Logout success",
                value={"refresh": "eyJhbGciOiJIUzI1NiIs..."},
                request_only=True,
            ),
        ],
        auth={"jwtAuth": []},
    )
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": 'Field "refresh" is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response(
                {"detail": "Token is invalid or already blacklisted."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"detail": "Successfully logged out."},
            status=status.HTTP_205_RESET_CONTENT,
        )
