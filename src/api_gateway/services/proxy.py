from collections.abc import Mapping

import httpx
from fastapi import HTTPException

# Upstream forwarding


async def forward_request(
    service_url: str,
    path: str,
    method: str,
    params: Mapping[str, str] | None = None,
    body: bytes | None = None,
    headers: Mapping[str, str] | None = None,
) -> httpx.Response:
    url = f"{service_url.rstrip('/')}/{path.lstrip('/')}"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.request(
                method=method,
                url=url,
                params=params,
                content=body,
                headers=headers,
            )

            return response

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Microservice timeout")

    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Microservice unavailable")
