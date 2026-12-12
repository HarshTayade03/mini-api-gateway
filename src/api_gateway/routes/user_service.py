from fastapi import APIRouter, Request, Response

from api_gateway.config import settings
from api_gateway.services.proxy import forward_request

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.api_route(
    "/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
)
async def user_gateway(path: str, request: Request) -> Response:
    response = await forward_request(
        service_url=settings.USER_SERVICE_URL,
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
            "content-type": response.headers.get("content-type", "application/json"),
        },
    )
