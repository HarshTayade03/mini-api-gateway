from collections.abc import Mapping

from fastapi import APIRouter, Request, Response

from api_gateway.services.proxy import forward_request

ALLOWED_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
FORWARDED_REQUEST_HEADERS = ("content-type", "authorization")
FORWARDED_RESPONSE_HEADERS = ("content-type",)


def _pick_headers(
    headers: Mapping[str, str],
    allowed: tuple[str, ...],
) -> dict[str, str]:
    picked: dict[str, str] = {}
    for name in allowed:
        value = headers.get(name)
        if value is not None:
            picked[name] = value
    return picked


def create_service_router(
    prefix: str,
    tag: str,
    service_url: str,
) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.api_route("/{path:path}", methods=ALLOWED_METHODS)
    async def proxy_route(path: str, request: Request) -> Response:
        response = await forward_request(
            client=request.app.state.http_client,
            service_url=service_url,
            path=path,
            method=request.method,
            params=dict(request.query_params),
            body=await request.body(),
            headers=_pick_headers(request.headers, FORWARDED_REQUEST_HEADERS),
        )

        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=_pick_headers(response.headers, FORWARDED_RESPONSE_HEADERS),
        )

    return router
