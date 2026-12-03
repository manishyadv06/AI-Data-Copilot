import time
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from backend.services.metrics import REQUEST_COUNT, REQUEST_LATENCY

class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        endpoint = request.url.path
        
        if endpoint == "/metrics":
            return await call_next(request)
            
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception as e:
            status_code = 500
            raise e
        finally:
            latency = time.time() - start_time
            REQUEST_COUNT.labels(method=request.method, endpoint=endpoint, status=str(status_code)).inc()
            REQUEST_LATENCY.labels(endpoint=endpoint).observe(latency)
