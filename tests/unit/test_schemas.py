"""
Unit tests for schemas module
"""

import pytest
from pydantic import ValidationError
from backend.schemas import StudentInput, RiskFactor, Scholarship


class TestStudentInput:
    """Test StudentInput schema validation"""
    
    def test_valid_student_input(self, sample_student_data):
        """Test valid student input creation"""
        student = StudentInput(**sample_student_data)
        assert student.name == 'Test Student'
        assert student.age == 16
        assert student.gender == 'Female'
    
    def test_age_validation(self, sample_student_data):
        """Test age validation"""
        # Test invalid age (too young)
        invalid_data = sample_student_data.copy()
        invalid_data['age'] = 3
        with pytest.raises(ValidationError):
            StudentInput(**invalid_data)
        
        # Test invalid age (too old)
        invalid_data['age'] = 35
        with pytest.raises(ValidationError):
            StudentInput(**invalid_data)
    
    def test_phone_number_validation(self, sample_student_data):
        """Test phone number validation"""
        # Valid 10-digit number
        data = sample_student_data.copy()
        data['phone_number'] = '9876543210'
        student = StudentInput(**data)
        assert student.phone_number == '9876543210'
        
        # Valid with country code
        data['phone_number'] = '+919876543210'
        student = StudentInput(**data)
        assert student.phone_number == '9876543210'
        
        # Invalid phone
        data['phone_number'] = '123'
        with pytest.raises(ValidationError):
            StudentInput(**data)
    
    def test_email_validation(self, sample_student_data):
        """Test email validation"""
        # Valid email
        data = sample_student_data.copy()
        data['email'] = 'test@example.com'
        student = StudentInput(**data)
        assert student.email == 'test@example.com'
        
        # Invalid email
        data['email'] = 'invalid-email'
        with pytest.raises(ValidationError):
            StudentInput(**data)
    
    def test_text_sanitization(self, sample_student_data):
        """Test XSS prevention in text fields"""
        data = sample_student_data.copy()
        data['name'] = '<script>alert("xss")</script>Test'
        student = StudentInput(**data)
        # HTML should be escaped
        assert '<script>' not in student.name
        assert '&lt;script&gt;' in student.name or 'alert' not in student.name
    
    def test_income_normalization(self, sample_student_data):
        """Test family income normalization"""
        data = sample_student_data.copy()
        
        # Test BPL variations
        data['family_income'] = 'bpl'
        student = StudentInput(**data)
        assert student.family_income == 'Below Poverty Line'
        
        # Test low income
        data['family_income'] = 'low'
        student = StudentInput(**data)
        assert student.family_income == 'Low'
    
    def test_gender_validation(self, sample_student_data):
        """Test gender validation and normalization"""
        data = sample_student_data.copy()
        
        # Valid genders
        for gender in ['male', 'female', 'other']:
            data['gender'] = gender
            student = StudentInput(**data)
            assert student.gender.lower() == gender
        
        # Invalid gender
        data['gender'] = 'invalid'
        with pytest.raises(ValidationError):
            StudentInput(**data)


class TestRiskFactor:
    """Test RiskFactor schema"""
    
    def test_valid_risk_factor(self):
        """Test valid risk factor creation"""
        risk = RiskFactor(
            category='financial',
            factor='Low family income',
            severity='high',
            score=20.0,
            explanation='Test explanation'
        )
        assert risk.category == 'financial'
        assert risk.severity == 'high'
        assert risk.score == 20.0
    
    def test_severity_validation(self):
        """Test severity level validation"""
        # Valid severities
        for severity in ['low', 'medium', 'high', 'critical']:
            risk = RiskFactor(
                category='test',
                factor='test',
                severity=severity,
                score=10.0
            )
            assert risk.severity == severity
        
        # Invalid severity
        with pytest.raises(ValidationError):
            RiskFactor(
                category='test',
                factor='test',
                severity='invalid',
                score=10.0
            )


class TestScholarship:
    """Test Scholarship schema"""
    
    def test_valid_scholarship(self):
        """Test valid scholarship creation"""
        scholarship = Scholarship(
            name='Test Scholarship',
            education_level='High School',
            category='Merit',
            benefits='Rs 10,000',
            deadline='31st Dec',
            relevance_score=0.95,
            content='Test content'
        )
        assert scholarship.name == 'Test Scholarship'
        assert scholarship.relevance_score == 0.95
    
    def test_relevance_score_validation(self):
        """Test relevance score is between 0 and 1"""
        # Valid score
        scholarship = Scholarship(
            name='Test',
            education_level='High School',
            category='Merit',
            benefits='Rs 10,000',
            deadline='31st Dec',
            relevance_score=0.5,
            content='Test'
        )
        assert 0 <= scholarship.relevance_score <= 1
        
        # Invalid score (too high)
        with pytest.raises(ValidationError):
            Scholarship(
                name='Test',
                education_level='High School',
                category='Merit',
                benefits='Rs 10,000',
                deadline='31st Dec',
                relevance_score=1.5,
                content='Test'
            )
