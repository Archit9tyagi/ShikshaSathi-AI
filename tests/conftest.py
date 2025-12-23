"""
Test configuration and fixtures for pytest
"""

import pytest
import os
from pathlib import Path

# Set test environment
os.environ['FLASK_ENV'] = 'testing'
os.environ['DEBUG'] = 'True'

@pytest.fixture(scope='session')
def test_config():
    """Test configuration fixture"""
    from backend.config import TestingConfig
    return TestingConfig

@pytest.fixture(scope='session')
def app(test_config):
    """Flask application fixture"""
    from backend.app import create_app
    app = create_app('testing')
    return app

@pytest.fixture
def client(app):
    """Flask test client fixture"""
    return app.test_client()

@pytest.fixture
def runner(app):
    """Flask CLI runner fixture"""
    return app.test_cli_runner()

@pytest.fixture
def sample_student_data():
    """Sample student input data for testing"""
    return {
        'name': 'Test Student',
        'age': 16,
        'gender': 'Female',
        'education_level': 'Class 10',
        'location': 'Rural Maharashtra',
        'family_income': 'Below Poverty Line',
        'caste': 'SC',
        'disability_status': 'No',
        'academic_performance': 'Average',
        'phone_number': '9876543210',
        'email': 'test@example.com'
    }

@pytest.fixture
def sample_student_input(sample_student_data):
    """Sample StudentInput model for testing"""
    from backend.schemas import StudentInput
    return StudentInput(**sample_student_data)

@pytest.fixture(scope='session')
def sample_scholarship_data():
    """Sample scholarship data for testing"""
    return [
        {
            'scholarship_name': 'Test Scholarship 1',
            'eligibility': 'Students in Class 9-12',
            'education_level': 'High School',
            'category': 'Merit-cum-Means',
            'benefits': 'Rs 10,000 per year',
            'deadline': '31st December',
            'application_process': 'Apply online',
            'state': 'All India',
            'gender': 'All',
            'caste': 'All',
            'income_limit': '2 lakh',
            'official_link': 'https://test.com'
        }
    ]
