from fastapi import APIRouter, Request, Response

from api_gateway.services.proxy import forward_request

ALLOWED_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]


def create_service_router(
    prefix: str,
    tag: str,
    service_url: str,
) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.api_route("/{path:path}", methods=ALLOWED_METHODS)
    async def proxy_route(path: str, request: Request) -> Response:
        response = await forward_request(
            service_url=service_url,
            path=path,
            method=request.method,
            params=dict(request.query_params),
            body=await request.body(),
            headers={
                "content-type": request.headers.get("content-type", "application/json"),
                "authorization": request.headers.get("authorization", ""),
            },
        )

        return Response(
            content=response.content,
            status_code=response.status_code,
            headers={
                "content-type": response.headers.get(
                    "content-type", "application/json"
                ),
            },
        )

    return router
