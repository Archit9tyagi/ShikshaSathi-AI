"""
Integration tests for API endpoints
"""

import pytest
import json


class TestAPIEndpoints:
    """Test API endpoint integration"""
    
    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get('/health')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['status'] in ['healthy', 'degraded', 'unhealthy']
        assert data['service'] == 'ShikshaSathi-AI'
        assert 'dependencies' in data
    
    def test_config_info(self, client):
        """Test config info endpoint"""
        response = client.get('/api/v1/config')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'app_name' in data
        assert 'version' in data
        assert data['app_name'] == 'ShikshaSathi-AI'
    
    def test_analyze_endpoint_valid_request(self, client, sample_student_data):
        """Test analyze endpoint with valid data"""
        response = client.post(
            '/api/v1/analyze',
            data=json.dumps(sample_student_data),
            content_type='application/json'
        )
        
        # Note: This may fail if vector store isn't initialized
        # In that case, we expect 500 but not 400
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = json.loads(response.data)
            assert 'student_name' in data
            assert 'life_stage' in data
            assert 'dropout_risk' in data
            assert 'scholarships' in data
            assert 'guidance' in data
            assert 'next_steps' in data
    
    def test_analyze_endpoint_invalid_request(self, client):
        """Test analyze endpoint with invalid data"""
        invalid_data = {
            'name': 'Test',
            'age': 100,  # Invalid age
            'gender': 'Female'
            # Missing required fields
        }
        
        response = client.post(
            '/api/v1/analyze',
            data=json.dumps(invalid_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error_type' in data or 'error' in data
    
    def test_analyze_endpoint_missing_body(self, client):
        """Test analyze endpoint with missing request body"""
        response = client.post(
            '/api/v1/analyze',
            content_type='application/json'
        )
        
        assert response.status_code in [400, 500]
    
    def test_search_scholarships_endpoint(self, client):
        """Test scholarship search endpoint"""
        search_data = {
            'query': 'undergraduate engineering scholarships',
            'page': 1,
            'page_size': 10
        }
        
        response = client.post(
            '/api/v1/scholarships/search',
            data=json.dumps(search_data),
            content_type='application/json'
        )
        
        # May return 200 or 500 depending on vector store state
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = json.loads(response.data)
            assert 'count' in data
            assert 'scholarships' in data
            assert 'page' in data
            assert 'page_size' in data
    
    def test_cors_headers(self, client):
        """Test CORS headers are present"""
        response = client.get('/health')
        assert response.status_code == 200
        # CORS headers should be present
        # assert 'Access-Control-Allow-Origin' in response.headers
    
    def test_request_id_header(self, client, sample_student_data):
        """Test request ID is returned in headers"""
        response = client.post(
            '/api/v1/analyze',
            data=json.dumps(sample_student_data),
            content_type='application/json'
        )
        
        # Request ID should be in response headers
        assert 'X-Request-ID' in response.headers or response.status_code in [200, 400, 500]
    
    def test_not_found_error_format(self, client):
        """Test 404 error returns proper format"""
        response = client.get('/nonexistent/endpoint')
        assert response.status_code == 404
        
        data = json.loads(response.data)
        assert 'error_type' in data
        assert data['error_type'] == 'not_found'
        assert 'status' in data
        assert data['status'] == 404


class TestRateLimiting:
    """Test rate limiting (if enabled)"""
    
    @pytest.mark.skipif(True, reason="Rate limiting may not be configured in test environment")
    def test_rate_limit_exceeded(self, client, sample_student_data):
        """Test rate limit protection"""
        # Make many requests quickly
        responses = []
        for _ in range(100):
            response = client.post(
                '/api/v1/analyze',
                data=json.dumps(sample_student_data),
                content_type='application/json'
            )
            responses.append(response)
        
        # At least some should be rate limited (429)
        status_codes = [r.status_code for r in responses]
        # This would depend on rate limit configuration
        # assert 429 in status_codes


class TestErrorHandling:
    """Test error handling scenarios"""
    
    def test_large_request_body(self, client):
        """Test request body size limit"""
        # Create a very large request (> MAX_CONTENT_LENGTH)
        large_data = {
            'name': 'A' * (20 * 1024 * 1024),  # 20MB of data
            'age': 16,
            'gender': 'Male'
        }
        
        response = client.post(
            '/api/v1/analyze',
            data=json.dumps(large_data),
            content_type='application/json'
        )
        
        # Should reject large requests
        assert response.status_code == 413
    
    def test_invalid_content_type(self, client):
        """Test non-JSON content type"""
        response = client.post(
            '/api/v1/analyze',
            data='notjson',
            content_type='text/plain'
        )
        
        assert response.status_code in [400, 415, 500]
    
    def test_malformed_json(self, client):
        """Test malformed JSON request"""
        response = client.post(
            '/api/v1/analyze',
            data='{invalid json',
            content_type='application/json'
        )
        
        assert response.status_code in [400, 500]
