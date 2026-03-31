"""HTTP Request system with Builder and Decorator patterns."""

from abc import ABC, abstractmethod
from typing import Dict, Optional, Callable, Any
from dataclasses import dataclass
import time
import json

# ============ Request Builder Pattern ============

@dataclass
class HttpRequest:
    url: str
    method: str
    headers: Dict[str, str]
    body: Optional[bytes]
    timeout: int
    retries: int
    auth_token: Optional[str]
    proxy: Optional[str]
    ssl_verify: bool
    follow_redirects: bool
    cache_ttl: int
    compression: Optional[str]

class HttpRequestBuilder:
    """Fluent interface builder for HttpRequest."""
    
    def __init__(self, url: str):
        self._url = url
        self._method = "GET"
        self._headers = {}
        self._body = None
        self._timeout = 30
        self._retries = 3
        self._auth_token = None
        self._proxy = None
        self._ssl_verify = True
        self._follow_redirects = True
        self._cache_ttl = 0
        self._compression = None
    
    def method(self, method: str) -> 'HttpRequestBuilder':
        allowed_methods = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']
        if method.upper() not in allowed_methods:
            raise ValueError(f"Method must be one of {allowed_methods}")
        self._method = method.upper()
        return self
    
    def header(self, key: str, value: str) -> 'HttpRequestBuilder':
        self._headers[key] = value
        return self
    
    def headers(self, headers: Dict[str, str]) -> 'HttpRequestBuilder':
        self._headers.update(headers)
        return self
    
    def body(self, body: bytes) -> 'HttpRequestBuilder':
        self._body = body
        if self._method == "GET":
            raise ValueError("GET requests cannot have body")
        return self
    
    def json_body(self, data: dict) -> 'HttpRequestBuilder':
        self._body = json.dumps(data).encode('utf-8')
        self.header('Content-Type', 'application/json')
        return self
    
    def timeout(self, seconds: int) -> 'HttpRequestBuilder':
        if seconds <= 0:
            raise ValueError("Timeout must be positive")
        self._timeout = seconds
        return self
    
    def retries(self, count: int) -> 'HttpRequestBuilder':
        if count < 0:
            raise ValueError("Retries cannot be negative")
        self._retries = count
        return self
    
    def with_auth(self, token: str) -> 'HttpRequestBuilder':
        self._auth_token = token
        self.header('Authorization', f'Bearer {token}')
        return self
    
    def proxy(self, proxy_url: str) -> 'HttpRequestBuilder':
        self._proxy = proxy_url
        return self
    
    def disable_ssl_verify(self) -> 'HttpRequestBuilder':
        self._ssl_verify = False
        return self
    
    def disable_redirects(self) -> 'HttpRequestBuilder':
        self._follow_redirects = False
        return self
    
    def cache(self, ttl_seconds: int) -> 'HttpRequestBuilder':
        self._cache_ttl = ttl_seconds
        return self
    
    def compress(self, algorithm: str = 'gzip') -> 'HttpRequestBuilder':
        self._compression = algorithm
        self.header('Accept-Encoding', algorithm)
        return self
    
    def build(self) -> HttpRequest:
        """Validate and build the final request object."""
        if not self._url.startswith(('http://', 'https://')):
            raise ValueError("URL must start with http:// or https://")
        
        return HttpRequest(
            url=self._url,
            method=self._method,
            headers=self._headers,
            body=self._body,
            timeout=self._timeout,
            retries=self._retries,
            auth_token=self._auth_token,
            proxy=self._proxy,
            ssl_verify=self._ssl_verify,
            follow_redirects=self._follow_redirects,
            cache_ttl=self._cache_ttl,
            compression=self._compression
        )

# ============ Decorator Pattern for Middleware ============

class Middleware(ABC):
    """Base middleware interface."""
    
    @abstractmethod
    def process(self, request: HttpRequest, next_middleware: Callable) -> Any:
        """Process request and call next middleware."""
        pass

class NullMiddleware(Middleware):
    """Null Object pattern - does nothing."""
    
    def process(self, request: HttpRequest, next_middleware: Callable) -> Any:
        return next_middleware(request)

class LoggingMiddleware(Middleware):
    def __init__(self, logger=None):
        self.logger = logger or print
    
    def process(self, request: HttpRequest, next_middleware: Callable) -> Any:
        self.logger(f"Request: {request.method} {request.url}")
        start = time.time()
        response = next_middleware(request)
        self.logger(f"Response time: {time.time() - start:.3f}s")
        return response

class AuthMiddleware(Middleware):
    def process(self, request: HttpRequest, next_middleware: Callable) -> Any:
        if request.auth_token:
            # Token validation logic here
            pass
        return next_middleware(request)

class CacheMiddleware(Middleware):
    def __init__(self, cache_ttl: int = 60):
        self.cache = {}
        self.cache_ttl = cache_ttl
    
    def process(self, request: HttpRequest, next_middleware: Callable) -> Any:
        cache_key = f"{request.method}:{request.url}"
        
        if cache_key in self.cache:
            cached_response, timestamp = self.cache[cache_key]
            if time.time() - timestamp < self.cache_ttl:
                return cached_response
        
        response = next_middleware(request)
        self.cache[cache_key] = (response, time.time())
        return response

class RetryMiddleware(Middleware):
    def __init__(self, max_retries: int = 3, delay: float = 1.0):
        self.max_retries = max_retries
        self.delay = delay
    
    def process(self, request: HttpRequest, next_middleware: Callable) -> Any:
        last_error = None
        for attempt in range(self.max_retries):
            try:
                return next_middleware(request)
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    time.sleep(self.delay * (2 ** attempt))  # Exponential backoff
        raise last_error

class CompressionMiddleware(Middleware):
    def __init__(self, algorithm: str = 'gzip'):
        self.algorithm = algorithm
    
    def process(self, request: HttpRequest, next_middleware: Callable) -> Any:
        # Compress request body if needed
        response = next_middleware(request)
        # Decompress response if needed
        return response

# ============ Middleware Chain Builder ============

class MiddlewareChain:
    """Builds and executes middleware chain."""
    
    def __init__(self, handler: Callable):
        self.handler = handler
        self.middlewares = []
    
    def add(self, middleware: Middleware) -> 'MiddlewareChain':
        self.middlewares.append(middleware)
        return self
    
    def build(self) -> Callable:
        """Build the chain as a single function."""
        chain = self.handler
        for middleware in reversed(self.middlewares):
            chain = self._wrap(middleware, chain)
        return chain
    
    def _wrap(self, middleware: Middleware, next_func: Callable) -> Callable:
        def wrapped(request: HttpRequest) -> Any:
            return middleware.process(request, next_func)
        return wrapped

# ============ HTTP Client ============

def send_http(request: HttpRequest) -> dict:
    """Mock HTTP sending function."""
    return {"status": 200, "data": "Response data"}

class HttpClient:
    def __init__(self, middleware_chain: Optional[MiddlewareChain] = None):
        self.middleware_chain = middleware_chain or MiddlewareChain(send_http)
    
    def execute(self, request: HttpRequest) -> dict:
        executor = self.middleware_chain.build()
        return executor(request)
    
    @staticmethod
    def create_default() -> 'HttpClient':
        """Create client with common middleware chain."""
        chain = MiddlewareChain(send_http)
        chain.add(LoggingMiddleware())
        chain.add(RetryMiddleware(max_retries=3))
        chain.add(CacheMiddleware(cache_ttl=60))
        chain.add(CompressionMiddleware())
        return HttpClient(chain)

# ============ Usage Example ============

def example_usage():
    # Build request using fluent interface
    request = (HttpRequestBuilder("https://api.example.com/users")
               .method("POST")
               .json_body({"name": "John", "email": "john@example.com"})
               .with_auth("token123")
               .timeout(10)
               .retries(2)
               .cache(300)
               .compress()
               .build())
    
    # Create client with custom middleware
    client = HttpClient.create_default()
    response = client.execute(request)
    return response