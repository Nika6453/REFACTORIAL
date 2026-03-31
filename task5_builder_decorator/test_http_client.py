import unittest
from unittest.mock import Mock, patch
from http_client import *

class TestHttpRequestBuilder(unittest.TestCase):
    
    def test_builder_minimal_request(self):
        request = HttpRequestBuilder("https://example.com").build()
        self.assertEqual(request.url, "https://example.com")
        self.assertEqual(request.method, "GET")
        self.assertEqual(request.timeout, 30)
    
    def test_builder_fluent_interface(self):
        request = (HttpRequestBuilder("https://api.example.com")
                  .method("POST")
                  .json_body({"key": "value"})
                  .with_auth("token")
                  .timeout(5)
                  .build())
        
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.auth_token, "token")
        self.assertEqual(request.timeout, 5)
        self.assertIn("Authorization", request.headers)
    
    def test_builder_validation(self):
        with self.assertRaises(ValueError):
            HttpRequestBuilder("invalid-url").build()
        
        with self.assertRaises(ValueError):
            (HttpRequestBuilder("https://example.com")
             .method("INVALID")
             .build())
    
    def test_builder_no_body_on_get(self):
        with self.assertRaises(ValueError):
            (HttpRequestBuilder("https://example.com")
             .method("GET")
             .body(b"data")
             .build())

class TestMiddlewareDecorator(unittest.TestCase):
    
    def test_logging_middleware(self):
        mock_logger = Mock()
        middleware = LoggingMiddleware(mock_logger)
        
        def handler(req):
            return {"status": 200}
        
        request = HttpRequestBuilder("https://example.com").build()
        result = middleware.process(request, handler)
        
        mock_logger.assert_called()
        self.assertEqual(result["status"], 200)
    
    def test_cache_middleware(self):
        cache_middleware = CacheMiddleware(cache_ttl=60)
        
        call_count = 0
        def handler(req):
            nonlocal call_count
            call_count += 1
            return {"data": "response"}
        
        request = HttpRequestBuilder("https://example.com").build()
        
        # First call - should execute handler
        result1 = cache_middleware.process(request, handler)
        # Second call - should return cached
        result2 = cache_middleware.process(request, handler)
        
        self.assertEqual(call_count, 1)
        self.assertEqual(result1, result2)
    
    def test_retry_middleware(self):
        retry_middleware = RetryMiddleware(max_retries=3, delay=0.01)
        
        call_count = 0
        def failing_handler(req):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("Network error")
            return {"status": 200}
        
        request = HttpRequestBuilder("https://example.com").build()
        result = retry_middleware.process(request, failing_handler)
        
        self.assertEqual(call_count, 3)
        self.assertEqual(result["status"], 200)
    
    def test_middleware_chain(self):
        order = []
        
        class TrackingMiddleware(Middleware):
            def __init__(self, name):
                self.name = name
            def process(self, req, next_mw):
                order.append(f"before_{self.name}")
                result = next_mw(req)
                order.append(f"after_{self.name}")
                return result
        
        chain = MiddlewareChain(lambda req: {"status": 200})
        chain.add(TrackingMiddleware("A"))
        chain.add(TrackingMiddleware("B"))
        
        executor = chain.build()
        request = HttpRequestBuilder("https://example.com").build()
        executor(request)
        
        # Order should be: before_A, before_B, handler, after_B, after_A
        self.assertEqual(order[0], "before_A")
        self.assertEqual(order[1], "before_B")
        self.assertEqual(order[-1], "after_A")
    
    def test_null_middleware(self):
        null_mw = NullMiddleware()
        handler_called = False
        
        def handler(req):
            nonlocal handler_called
            handler_called = True
            return {}
        
        request = HttpRequestBuilder("https://example.com").build()
        null_mw.process(request, handler)
        
        self.assertTrue(handler_called)

class TestHttpClient(unittest.TestCase):
    
    def test_client_execution(self):
        request = HttpRequestBuilder("https://example.com").build()
        
        client = HttpClient()
        response = client.execute(request)
        
        self.assertIn("status", response)
    
    def test_custom_middleware_chain(self):
        mock_middleware = Mock(spec=Middleware)
        mock_middleware.process.side_effect = lambda req, next_mw: next_mw(req)
        
        chain = MiddlewareChain(lambda req: {"status": 200})
        chain.add(mock_middleware)
        
        client = HttpClient(chain)
        request = HttpRequestBuilder("https://example.com").build()
        client.execute(request)
        
        mock_middleware.process.assert_called_once()

if __name__ == '__main__':
    unittest.main()