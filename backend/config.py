"""
Configuration Module
Manages environment variables and application settings with environment-specific configurations
"""

import os
from typing import Optional, Dict, Any
from dotenv import load_dotenv
from pathlib import Path
import logging

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)


class BaseConfig:
    """
    Base configuration class with common settings
    All environment-specific configs inherit from this
    """
    
    # Application Info
    APP_NAME: str = "ShikshaSathi-AI"
    APP_VERSION: str = "1.0.0"
    
    # Server Configuration
    PORT: int = int(os.getenv('PORT', '5000'))
    HOST: str = os.getenv('HOST', '0.0.0.0')
    DEBUG: bool = False
    TESTING: bool = False
    
    # Database/Storage Paths
    BASE_DIR: Path = Path(__file__).parent.parent
    DATA_DIR: Path = BASE_DIR / 'data'
    EMBEDDINGS_DIR: Path = BASE_DIR / 'embeddings'
    LOGS_DIR: Path = BASE_DIR / 'logs'
    SCHOLARSHIP_DATA_PATH: Path = DATA_DIR / 'scholarships.csv'
    VECTOR_STORE_PATH: Path = EMBEDDINGS_DIR / 'vector_store'
    
    # AI Model Configuration
    ANTHROPIC_API_KEY: Optional[str] = os.getenv('ANTHROPIC_API_KEY')
    EMBEDDINGS_MODEL: str = os.getenv('EMBEDDINGS_MODEL', 'sentence-transformers/all-MiniLM-L6-v2')
    CLAUDE_MODEL: str = os.getenv('CLAUDE_MODEL', 'claude-sonnet-4-20250514')
    MAX_TOKENS: int = int(os.getenv('MAX_TOKENS', '1000'))
    TEMPERATURE: float = float(os.getenv('TEMPERATURE', '0.7'))
    
    # AI Request Configuration
    AI_TIMEOUT_SECONDS: int = int(os.getenv('AI_TIMEOUT_SECONDS', '30'))
    AI_MAX_RETRIES: int = int(os.getenv('AI_MAX_RETRIES', '3'))
    AI_RETRY_DELAY: float = float(os.getenv('AI_RETRY_DELAY', '1.0'))
    
    # Retrieval Configuration
    TOP_K_SCHOLARSHIPS: int = int(os.getenv('TOP_K_SCHOLARSHIPS', '5'))
    SIMILARITY_THRESHOLD: float = float(os.getenv('SIMILARITY_THRESHOLD', '0.7'))
    MIN_SCHOLARSHIPS: int = int(os.getenv('MIN_SCHOLARSHIPS', '3'))
    MAX_SCHOLARSHIPS: int = int(os.getenv('MAX_SCHOLARSHIPS', '10'))
    
    # Risk Assessment Configuration (moved from hardcoded values)
    RISK_WEIGHTS: Dict[str, float] = {
        'financial': float(os.getenv('RISK_WEIGHT_FINANCIAL', '0.40')),
        'academic': float(os.getenv('RISK_WEIGHT_ACADEMIC', '0.20')),
        'geographical': float(os.getenv('RISK_WEIGHT_GEOGRAPHICAL', '0.15')),
        'social': float(os.getenv('RISK_WEIGHT_SOCIAL', '0.15')),
        'health': float(os.getenv('RISK_WEIGHT_HEALTH', '0.10'))
    }
    
    RISK_THRESHOLDS: Dict[str, int] = {
        'critical': int(os.getenv('RISK_THRESHOLD_CRITICAL', '50')),
        'high': int(os.getenv('RISK_THRESHOLD_HIGH', '30')),
        'medium': int(os.getenv('RISK_THRESHOLD_MEDIUM', '15'))
    }
    
    # Logging Configuration
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FORMAT: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    LOG_FILE: str = 'shikshaSathi.log'
    LOG_MAX_BYTES: int = int(os.getenv('LOG_MAX_BYTES', str(10 * 1024 * 1024)))  # 10MB
    LOG_BACKUP_COUNT: int = int(os.getenv('LOG_BACKUP_COUNT', '5'))
    
    # CORS Configuration
    CORS_ORIGINS: str = os.getenv('CORS_ORIGINS', '*')
    CORS_METHODS: str = os.getenv('CORS_METHODS', 'GET,POST,OPTIONS')
    CORS_ALLOW_HEADERS: str = os.getenv('CORS_ALLOW_HEADERS', 'Content-Type,Authorization')
    
    # Security Configuration
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    ALLOWED_HOSTS: str = os.getenv('ALLOWED_HOSTS', '*')
    MAX_CONTENT_LENGTH: int = int(os.getenv('MAX_CONTENT_LENGTH', str(16 * 1024 * 1024)))  # 16MB
    
    # Rate Limiting Configuration
    RATE_LIMIT_ENABLED: bool = os.getenv('RATE_LIMIT_ENABLED', 'True').lower() == 'true'
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv('RATE_LIMIT_PER_MINUTE', '60'))
    RATE_LIMIT_PER_HOUR: int = int(os.getenv('RATE_LIMIT_PER_HOUR', '1000'))
    
    # Cache Configuration
    CACHE_ENABLED: bool = os.getenv('CACHE_ENABLED', 'False').lower() == 'true'
    CACHE_TYPE: str = os.getenv('CACHE_TYPE', 'simple')  # simple, redis, memcached
    CACHE_DEFAULT_TIMEOUT: int = int(os.getenv('CACHE_DEFAULT_TIMEOUT', '300'))  # 5 minutes
    REDIS_URL: Optional[str] = os.getenv('REDIS_URL')
    REDIS_HOST: str = os.getenv('REDIS_HOST', 'localhost')
    REDIS_PORT: int = int(os.getenv('REDIS_PORT', '6379'))
    REDIS_DB: int = int(os.getenv('REDIS_DB', '0'))
    
    # Feature Flags
    ENABLE_AI_GUIDANCE: bool = os.getenv('ENABLE_AI_GUIDANCE', 'True').lower() == 'true'
    ENABLE_ANALYTICS: bool = os.getenv('ENABLE_ANALYTICS', 'False').lower() == 'true'
    ENABLE_DETAILED_LOGGING: bool = os.getenv('ENABLE_DETAILED_LOGGING', 'False').lower() == 'true'
    
    # WhatsApp Integration (for future)
    WHATSAPP_API_KEY: Optional[str] = os.getenv('WHATSAPP_API_KEY')
    WHATSAPP_PHONE_NUMBER: Optional[str] = os.getenv('WHATSAPP_PHONE_NUMBER')
    
    # Performance Monitoring
    ENABLE_PROFILING: bool = os.getenv('ENABLE_PROFILING', 'False').lower() == 'true'
    SLOW_QUERY_THRESHOLD: float = float(os.getenv('SLOW_QUERY_THRESHOLD', '1.0'))
    
    @classmethod
    def init_app(cls):
        """Initialize application-level configuration"""
        # Create necessary directories
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)
        cls.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        cls.setup_logging()
        
        # Validate configuration
        cls.validate()
        
        logger.info(f"{cls.APP_NAME} v{cls.APP_VERSION} configuration initialized")
    
    @classmethod
    def validate(cls):
        """
        Validates critical configuration settings
        Raises ValueError if configuration is invalid
        """
        errors = []
        warnings = []
        
        # Check API keys based on feature flags
        if cls.ENABLE_AI_GUIDANCE and not cls.ANTHROPIC_API_KEY:
            warnings.append("ANTHROPIC_API_KEY not set. AI guidance will use fallback mode.")
        
        # Validate numeric ranges
        if not (1 <= cls.PORT <= 65535):
            errors.append(f"Invalid PORT: {cls.PORT}. Must be between 1 and 65535.")
        
        if not (0 <= cls.TEMPERATURE <= 1):
            errors.append(f"Invalid TEMPERATURE: {cls.TEMPERATURE}. Must be between 0 and 1.")
        
        if cls.TOP_K_SCHOLARSHIPS < cls.MIN_SCHOLARSHIPS:
            errors.append(f"TOP_K_SCHOLARSHIPS ({cls.TOP_K_SCHOLARSHIPS}) must be >= MIN_SCHOLARSHIPS ({cls.MIN_SCHOLARSHIPS})")
        
        if cls.TOP_K_SCHOLARSHIPS > cls.MAX_SCHOLARSHIPS:
            errors.append(f"TOP_K_SCHOLARSHIPS ({cls.TOP_K_SCHOLARSHIPS}) must be <= MAX_SCHOLARSHIPS ({cls.MAX_SCHOLARSHIPS})")
        
        # Validate risk weights sum to reasonable value
        total_weight = sum(cls.RISK_WEIGHTS.values())
        if not (0.95 <= total_weight <= 1.05):
            warnings.append(f"Risk weights sum to {total_weight}, expected ~1.0. Weights will be normalized.")
        
        # Validate risk thresholds
        if not (cls.RISK_THRESHOLDS['medium'] < cls.RISK_THRESHOLDS['high'] < cls.RISK_THRESHOLDS['critical']):
            errors.append("Risk thresholds must be in order: medium < high < critical")
        
        # Check cache configuration
        if cls.CACHE_ENABLED and cls.CACHE_TYPE == 'redis' and not cls.REDIS_URL:
            if not cls.REDIS_HOST:
                errors.append("Redis cache enabled but REDIS_HOST not configured")
        
        # Check file paths
        if not cls.SCHOLARSHIP_DATA_PATH.exists():
            warnings.append(f"Scholarship data not found at {cls.SCHOLARSHIP_DATA_PATH}. Will create sample data.")
        
        # Production secret key check
        if cls.SECRET_KEY == 'dev-secret-key-change-in-production' and not cls.DEBUG:
            errors.append("SECRET_KEY must be changed in production environment!")
        
        # Log warnings
        for warning in warnings:
            logger.warning(warning)
        
        # Raise errors
        if errors:
            for error in errors:
                logger.error(error)
            raise ValueError(f"Configuration validation failed: {'; '.join(errors)}")
        
        logger.info("Configuration validation passed")
    
    @classmethod
    def setup_logging(cls):
        """
        Sets up application-wide logging configuration with file rotation
        """
        from logging.handlers import RotatingFileHandler
        
        # Create formatter
        formatter = logging.Formatter(cls.LOG_FORMAT)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(getattr(logging, cls.LOG_LEVEL.upper()))
        
        # File handler with rotation
        log_file_path = cls.LOGS_DIR / cls.LOG_FILE
        file_handler = RotatingFileHandler(
            log_file_path,
            maxBytes=cls.LOG_MAX_BYTES,
            backupCount=cls.LOG_BACKUP_COUNT
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(logging.DEBUG if cls.ENABLE_DETAILED_LOGGING else logging.INFO)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)
        root_logger.addHandler(console_handler)
        root_logger.addHandler(file_handler)
        
        logger.info(f"Logging configured at {cls.LOG_LEVEL} level")
    
    @classmethod
    def get_config_summary(cls) -> Dict[str, Any]:
        """
        Returns a summary of current configuration (without sensitive data)
        """
        return {
            'app_name': cls.APP_NAME,
            'version': cls.APP_VERSION,
            'environment': cls.__name__,
            'debug': cls.DEBUG,
            'port': cls.PORT,
            'ai_guidance_enabled': cls.ENABLE_AI_GUIDANCE,
            'anthropic_api_configured': bool(cls.ANTHROPIC_API_KEY),
            'embeddings_model': cls.EMBEDDINGS_MODEL,
            'claude_model': cls.CLAUDE_MODEL,
            'top_k_scholarships': cls.TOP_K_SCHOLARSHIPS,
            'cache_enabled': cls.CACHE_ENABLED,
            'cache_type': cls.CACHE_TYPE,
            'rate_limit_enabled': cls.RATE_LIMIT_ENABLED,
            'data_directory': str(cls.DATA_DIR),
            'embeddings_directory': str(cls.EMBEDDINGS_DIR),
            'log_level': cls.LOG_LEVEL
        }


class DevelopmentConfig(BaseConfig):
    """Development environment configuration"""
    DEBUG = True
    ENABLE_DETAILED_LOGGING = True
    ENABLE_PROFILING = True
    LOG_LEVEL = 'DEBUG'
    
    # More permissive CORS for development
    CORS_ORIGINS = '*'
    
    # Lower rate limits for testing
    RATE_LIMIT_ENABLED = False


class ProductionConfig(BaseConfig):
    """Production environment configuration"""
    DEBUG = False
    TESTING = False
    
    # Strict CORS
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'https://yourdomain.com')
    
    # Enable all production features
    CACHE_ENABLED = True
    RATE_LIMIT_ENABLED = True
    ENABLE_ANALYTICS = True
    
    # Higher performance thresholds
    AI_TIMEOUT_SECONDS = 20
    SLOW_QUERY_THRESHOLD = 0.5
    
    @classmethod
    def validate(cls):
        """Additional production validations"""
        super().validate()
        
        if not cls.ANTHROPIC_API_KEY:
            logger.warning("Running in production without ANTHROPIC_API_KEY. AI features will be limited.")
        
        if cls.SECRET_KEY == 'dev-secret-key-change-in-production':
            raise ValueError("SECRET_KEY must be set to a secure value in production!")
        
        if cls.CORS_ORIGINS == '*':
            logger.warning("CORS is set to allow all origins. This may be a security risk!")


class TestingConfig(BaseConfig):
    """Testing environment configuration"""
    TESTING = True
    DEBUG = True
    
    # Use in-memory cache for tests
    CACHE_TYPE = 'simple'
    CACHE_ENABLED = True
    
    # Disable external services in tests
    ENABLE_AI_GUIDANCE = False
    RATE_LIMIT_ENABLED = False
    
    # Fast timeouts for tests
    AI_TIMEOUT_SECONDS = 5
    
    # Use test directories
    BASE_DIR = Path(__file__).parent.parent / 'tests' / 'temp'


# Configuration dictionary
config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(env: Optional[str] = None) -> BaseConfig:
    """
    Get configuration based on environment
    
    Args:
        env: Environment name (development, production, testing)
             If None, reads from FLASK_ENV or defaults to development
    
    Returns:
        Configuration class for the specified environment
    """
    if env is None:
        env = os.getenv('FLASK_ENV', os.getenv('ENV', 'development'))
    
    config_class = config_by_name.get(env, DevelopmentConfig)
    logger.info(f"Loading configuration for environment: {env}")
    return config_class


# Initialize configuration on module import
try:
    env = os.getenv('FLASK_ENV', os.getenv('ENV', 'development'))
    Config = get_config(env)
    Config.init_app()
except Exception as e:
    print(f"Configuration error: {e}")
    raise
