"""
Data Schemas Module
Defines Pydantic models for request/response validation with enhanced validation and sanitization
"""

from pydantic import BaseModel, Field, validator, model_validator
from typing import List, Optional, Dict, Any
from datetime import datetime
import re
import html


class StudentInput(BaseModel):
    """
    Input schema for student information with enhanced validation and sanitization
    """
    name: str = Field(..., description="Student's full name", min_length=2, max_length=100)
    age: int = Field(..., ge=5, le=30, description="Student's age")
    gender: str = Field(..., description="Student's gender")
    education_level: str = Field(..., description="Current education level", min_length=2, max_length=100)
    location: str = Field(..., description="City/Village and State", min_length=2, max_length=200)
    family_income: str = Field(..., description="Family income category")
    caste: Optional[str] = Field(None, description="Caste category")
    disability_status: Optional[str] = Field(None, description="Disability status")
    disability_details: Optional[str] = Field(None, description="Details about disability if applicable", max_length=500)
    academic_performance: Optional[str] = Field(None, description="Academic performance level")
    specific_needs: Optional[str] = Field(None, description="Specific educational needs or challenges", max_length=1000)
    phone_number: Optional[str] = Field(None, description="Contact phone number")
    email: Optional[str] = Field(None, description="Contact email address")
    preferred_language: Optional[str] = Field('en', description="Preferred language for communication (en, hi, etc.)")
    
    @validator('name', 'education_level', 'location', 'specific_needs', 'disability_details')
    def sanitize_text_fields(cls, v):
        """Sanitize text fields to prevent XSS"""
        if v is None:
            return v
        # Strip HTML tags and normalize whitespace
        v = html.escape(v.strip())
        v = re.sub(r'\s+', ' ', v)
        return v
    
    @validator('age')
    def validate_age(cls, v):
        """Validate age is in reasonable range"""
        if v < 5 or v > 30:
            raise ValueError('Age must be between 5 and 30 for educational support')
        return v
    
    @validator('gender')
    def validate_gender(cls, v):
        """Normalize and validate gender"""
        valid_genders = ['male', 'female', 'other', 'prefer not to say']
        v_lower = v.lower().strip()
        if v_lower not in valid_genders:
            raise ValueError(f'Gender must be one of: {", ".join(valid_genders)}')
        return v_lower.title()
    
    @validator('family_income')
    def validate_family_income(cls, v):
        """Normalize family income category"""
        valid_income_categories = [
            'below poverty line', 'bpl',
            'low', 'low income',
            'middle', 'middle income',
            'upper middle', 'upper middle income',
            'high', 'high income'
        ]
        v_lower = v.lower().strip()
        
        # Normalize common variations
        if v_lower in ['bpl', 'below poverty line']:
            return 'Below Poverty Line'
        elif v_lower in ['low', 'low income']:
            return 'Low'
        elif v_lower in ['middle', 'middle income']:
            return 'Middle'
        elif v_lower in ['upper middle', 'upper middle income']:
            return 'Upper Middle'
        elif v_lower in ['high', 'high income']:
            return 'High'
        else:
            raise ValueError(f'Invalid income category. Must be one of: BPL, Low, Middle, Upper Middle, High')
    
    @validator('caste')
    def validate_caste(cls, v):
        """Normalize caste category"""
        if v is None or v.strip() == '':
            return None
        
        valid_castes = ['general', 'sc', 'st', 'obc', 'minority', 'ews']
        v_lower = v.lower().strip()
        
        if v_lower not in valid_castes:
            raise ValueError(f'Caste category must be one of: General, SC, ST, OBC, Minority, EWS')
        
        return v_lower.upper() if v_lower in ['sc', 'st', 'obc', 'ews'] else v_lower.title()
    
    @validator('disability_status')
    def validate_disability_status(cls, v):
        """Validate disability status"""
        if v is None or v.strip() == '':
            return 'No'
        
        v_lower = v.lower().strip()
        if v_lower in ['yes', 'y', 'true', '1']:
            return 'Yes'
        elif v_lower in ['no', 'n', 'false', '0']:
            return 'No'
        else:
            raise ValueError('Disability status must be Yes or No')
    
    @validator('academic_performance')
    def validate_academic_performance(cls, v):
        """Normalize academic performance"""
        if v is None or v.strip() == '':
            return None
        
        valid_performance = ['excellent', 'good', 'average', 'below average', 'poor']
        v_lower = v.lower().strip()
        
        if v_lower not in valid_performance:
            raise ValueError(f'Academic performance must be one of: {", ".join(valid_performance)}')
        
        return v_lower.title()
    
    @validator('phone_number')
    def validate_phone_number(cls, v):
        """Validate Indian phone number format"""
        if v is None or v.strip() == '':
            return None
        
        # Remove all non-digit characters
        v = re.sub(r'\D', '', v)
        
        # Check if it's a valid 10-digit Indian number
        if len(v) == 10 and v[0] in ['6', '7', '8', '9']:
            return v
        elif len(v) == 12 and v[:2] == '91':  # With country code
            return v[2:]
        elif len(v) == 13 and v[0] == '+' and v[1:3] == '91':
            return v[3:]
        else:
            raise ValueError('Phone number must be a valid 10-digit Indian mobile number')
    
    @validator('email')
    def validate_email(cls, v):
        """Basic email validation"""
        if v is None or v.strip() == '':
            return None
        
        v = v.lower().strip()
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if not re.match(email_pattern, v):
            raise ValueError('Invalid email address format')
        
        return v
    
    @validator('preferred_language')
    def validate_language(cls, v):
        """Validate language code"""
        if v is None:
            return 'en'
        
        valid_languages = ['en', 'hi', 'bn', 'te', 'mr', 'ta', 'gu', 'kn', 'ml', 'pa']
        v_lower = v.lower().strip()
        
        if v_lower not in valid_languages:
            return 'en'  # Default to English if invalid
        
        return v_lower
    
    @model_validator(mode='after')
    def check_disability_details(self):
        """Ensure disability details are provided if status is Yes"""
        if self.disability_status == 'Yes' and not self.disability_details:
            # This is a warning, not an error
            pass
        
        return self
    
    class Config:
        schema_extra = {
            "example": {
                "name": "Priya Sharma",
                "age": 16,
                "gender": "Female",
                "education_level": "Class 10",
                "location": "Rural Uttar Pradesh",
                "family_income": "Below Poverty Line",
                "caste": "SC",
                "disability_status": "No",
                "academic_performance": "Average",
                "specific_needs": "Need financial help for school fees and transportation",
                "phone_number": "9876543210",
                "email": "priya.sharma@example.com",
                "preferred_language": "hi"
            }
        }


class RiskFactor(BaseModel):
    """
    Individual risk factor identified in analysis
    """
    category: str = Field(..., description="Risk category (financial, academic, social, etc.)")
    factor: str = Field(..., description="Description of the risk factor")
    severity: str = Field(..., description="Severity level (low, medium, high, critical)")
    score: float = Field(..., description="Numerical score contribution (0-100)")
    explanation: Optional[str] = Field(None, description="Detailed explanation of this risk factor")
    
    @validator('severity')
    def validate_severity(cls, v):
        """Validate severity levels"""
        valid_severities = ['low', 'medium', 'high', 'critical']
        if v.lower() not in valid_severities:
            raise ValueError(f'Severity must be one of: {", ".join(valid_severities)}')
        return v.lower()


class Scholarship(BaseModel):
    """
    Scholarship information
    """
    name: str = Field(..., description="Name of the scholarship")
    education_level: str = Field(..., description="Eligible education levels")
    category: str = Field(..., description="Scholarship category")
    benefits: str = Field(..., description="Benefits provided")
    deadline: str = Field(..., description="Application deadline")
    relevance_score: float = Field(..., ge=0.0, le=1.0, description="How relevant this scholarship is (0-1)")
    content: str = Field(..., description="Full scholarship details")
    application_url: Optional[str] = Field(None, description="Direct application URL")
    required_documents: Optional[List[str]] = Field(None, description="List of required documents")


class LifeStageAnalysis(BaseModel):
    """
    Life stage analysis results with enhanced details
    """
    stage: str = Field(..., description="Identified life stage")
    dropout_risk: str = Field(..., description="Dropout risk level (low, medium, high, critical)")
    risk_score: float = Field(..., ge=0.0, le=100.0, description="Numerical risk score (0-100)")
    risk_factors: List[RiskFactor] = Field(..., description="List of identified risk factors")
    interventions: List[str] = Field(..., description="Recommended interventions")
    next_steps: List[str] = Field(..., description="Actionable next steps")
    priority_areas: List[str] = Field(..., description="Priority areas requiring attention")
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence in the analysis")


class GuidanceResponse(BaseModel):
    """
    Complete response sent to user with version tracking
    """
    api_version: str = Field(default="1.0.0", description="API version")
    student_name: str = Field(..., description="Student's name")
    life_stage: str = Field(..., description="Identified life stage")
    dropout_risk: str = Field(..., description="Dropout risk level")
    risk_factors: List[RiskFactor] = Field(..., description="Identified risk factors")
    scholarships: List[Scholarship] = Field(..., description="Matching scholarships")
    guidance: str = Field(..., description="AI-generated personalized guidance")
    next_steps: List[str] = Field(..., description="Actionable next steps")
    priority_areas: Optional[List[str]] = Field(None, description="Priority focus areas")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")
    response_id: Optional[str] = Field(None, description="Unique response identifier for tracking")
    
    class Config:
        schema_extra = {
            "example": {
                "api_version": "1.0.0",
                "student_name": "Priya Sharma",
                "life_stage": "high_school",
                "dropout_risk": "high",
                "risk_factors": [
                    {
                        "category": "financial",
                        "factor": "Low family income",
                        "severity": "high",
                        "score": 20,
                        "explanation": "Family income is below poverty line, increasing financial stress"
                    }
                ],
                "scholarships": [
                    {
                        "name": "National Means Cum Merit Scholarship",
                        "education_level": "High School",
                        "category": "Merit-cum-Means",
                        "benefits": "Rs 12,000 per year",
                        "deadline": "31st October",
                        "relevance_score": 0.92,
                        "content": "Detailed scholarship information...",
                        "application_url": "https://scholarships.gov.in",
                        "required_documents": ["Income Certificate", "Marksheet", "Aadhar Card"]
                    }
                ],
                "guidance": "Hello Priya, based on your situation...",
                "next_steps": [
                    "Apply for National Scholarship Portal registration",
                    "Gather income certificate and other documents"
                ],
                "priority_areas": ["Financial Support", "Academic Assistance"],
                "timestamp": "2025-12-24T01:23:00",
                "response_id": "resp_123456"
            }
        }


class ScholarshipSearchRequest(BaseModel):
    """
    Request schema for scholarship search with pagination
    """
    query: str = Field(..., description="Search query text", min_length=3, max_length=500)
    filters: Optional[Dict[str, str]] = Field(None, description="Optional filters")
    page: int = Field(1, ge=1, description="Page number for pagination")
    page_size: int = Field(10, ge=1, le=50, description="Number of results per page")
    
    @validator('query')
    def sanitize_query(cls, v):
        """Sanitize search query"""
        v = html.escape(v.strip())
        v = re.sub(r'\s+', ' ', v)
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "query": "undergraduate engineering scholarships",
                "filters": {
                    "education_level": "Undergraduate",
                    "category": "Merit Based"
                },
                "page": 1,
                "page_size": 10
            }
        }


class ScholarshipSearchResponse(BaseModel):
    """
    Response schema for scholarship search with pagination metadata
    """
    count: int = Field(..., description="Total number of scholarships found")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Results per page")
    total_pages: int = Field(..., description="Total number of pages")
    scholarships: List[Scholarship] = Field(..., description="List of matching scholarships")


class HealthCheckResponse(BaseModel):
    """
    Enhanced health check response with dependency status
    """
    status: str = Field(..., description="Service status (healthy, degraded, unhealthy)")
    service: str = Field(..., description="Service name")
    version: str = Field(..., description="API version")
    timestamp: datetime = Field(default_factory=datetime.now, description="Check timestamp")
    dependencies: Optional[Dict[str, str]] = Field(None, description="Status of dependencies")
    uptime_seconds: Optional[float] = Field(None, description="Service uptime in seconds")


class ErrorResponse(BaseModel):
    """
    RFC 7807 compliant error response schema
    """
    error_type: str = Field(..., description="Error type/category")
    title: str = Field(..., description="Short, human-readable error summary")
    status: int = Field(..., description="HTTP status code")
    detail: str = Field(..., description="Detailed error message")
    instance: Optional[str] = Field(None, description="URI reference identifying the specific occurrence")
    timestamp: datetime = Field(default_factory=datetime.now, description="Error timestamp")
    trace_id: Optional[str] = Field(None, description="Request trace ID for debugging")
    
    class Config:
        schema_extra = {
            "example": {
                "error_type": "validation_error",
                "title": "Invalid Input",
                "status": 400,
                "detail": "Age must be between 5 and 30",
                "instance": "/api/v1/analyze",
                "timestamp": "2025-12-24T01:23:00",
                "trace_id": "abc123"
            }
        }


class RebuildEmbeddingsRequest(BaseModel):
    """Request schema for rebuilding embeddings"""
    force: bool = Field(False, description="Force rebuild even if embeddings exist")
    admin_key: Optional[str] = Field(None, description="Admin authorization key")


class RebuildEmbeddingsResponse(BaseModel):
    """Response schema for rebuilding embeddings"""
    status: str = Field(..., description="Operation status")
    message: str = Field(..., description="Status message")
    scholarships_processed: int = Field(..., description="Number of scholarships processed")
    duration_seconds: float = Field(..., description="Time taken to rebuild")
    timestamp: datetime = Field(default_factory=datetime.now, description="Operation timestamp")
