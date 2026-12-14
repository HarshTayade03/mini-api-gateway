from collections.abc import Mapping

import httpx
from fastapi import HTTPException

# Upstream forwarding


async def forward_request(
    client: httpx.AsyncClient,
    service_url: str,
    path: str,
    method: str,
    params: Mapping[str, str] | None = None,
    body: bytes | None = None,
    headers: Mapping[str, str] | None = None,
) -> httpx.Response:
    url = f"{service_url.rstrip('/')}/{path.lstrip('/')}"

    try:
        return await client.request(
            method=method,
            url=url,
            params=params,
            content=body,
            headers=headers,
        )

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Microservice timeout")

    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Microservice unavailable")
