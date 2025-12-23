"""
ShikshaSathi-AI Backend API
Main entry point with application factory pattern, error handlers, and middleware
Refactored for production with proper logging, error handling, and monitoring
"""

from flask import Flask, request, jsonify, g
from flask_cors import CORS
import os
import time
import uuid
from dotenv import load_dotenv
from typing import Dict, Any
import logging
from pydantic import ValidationError

from config import Config, get_config
from life_stage_analyzer import LifeStageAnalyzer
from rag_engine import RAGEngine
from schemas import (
    StudentInput, GuidanceResponse, ScholarshipSearchRequest,
    ErrorResponse, HealthCheckResponse, RebuildEmbeddingsRequest,
    RebuildEmbeddingsResponse
)

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# Global start time for uptime calculation
APP_START_TIME = time.time()


def create_app(config_name: str = None) -> Flask:
    """
    Application factory pattern for creating Flask app
    
    Args:
        config_name: Configuration environment name (development, production, testing)
        
    Returns:
        Configured Flask application
    """
    # Initialize Flask app
    app = Flask(__name__)
    
    # Load configuration
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', os.getenv('ENV', 'development'))
    
    app_config = get_config(config_name)
    app.config.from_object(app_config)
    app.config['APP_CONFIG'] = app_config  # Store for access in routes
    
    # Configure CORS
    cors_origins = app_config.CORS_ORIGINS.split(',') if ',' in app_config.CORS_ORIGINS else app_config.CORS_ORIGINS
    CORS(app, origins=cors_origins, methods=app_config.CORS_METHODS.split(','))
    
    # Set max content length
    app.config['MAX_CONTENT_LENGTH'] = app_config.MAX_CONTENT_LENGTH
    
    # Register middleware
    register_middleware(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Register routes
    register_routes(app)
    
    # Initialize core components (lazy loading)
    app.life_stage_analyzer = None
    app.rag_engine = None
    
    logger.info(f"ShikshaSathi-AI application created (environment={config_name})")
    
    return app


def register_middleware(app: Flask):
    """
    Register middleware for request processing
    
    Args:
        app: Flask application
    """
    
    @app.before_request
    def before_request():
        """Middleware executed before each request"""
        # Generate request ID for tracing
        g.request_id = request.headers.get('X-Request-ID', str(uuid.uuid4()))
        g.start_time = time.time()
        
        # Log incoming request
        if app.config['APP_CONFIG'].ENABLE_DETAILED_LOGGING:
            logger.info(f"[{g.request_id}] {request.method} {request.path} from {request.remote_addr}")
    
    @app.after_request
    def after_request(response):
        """Middleware executed after each request"""
        # Calculate request duration
        if hasattr(g, 'start_time'):
            duration = time.time() - g.start_time
            
            # Add  custom headers
            response.headers['X-Request-ID'] = g.request_id
            response.headers['X-Response-Time'] = f"{duration:.3f}s"
            
            # Log request completion
            logger.info(f"[{g.request_id}] {request.method} {request.path} - {response.status_code} - {duration:.3f}s")
            
            # Log slow queries
            if duration > app.config['APP_CONFIG'].SLOW_QUERY_THRESHOLD:
                logger.warning(f"[{g.request_id}] SLOW REQUEST: {request.method} {request.path} took {duration:.3f}s")
        
        return response


def register_error_handlers(app: Flask):
    """
    Register error handlers for common HTTP errors and exceptions
    
    Args:
        app: Flask application
    """
    
    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        """Handle Pydantic validation errors"""
        logger.error(f"Validation error: {str(error)}", exc_info=True)
        
        error_response = ErrorResponse(
            error_type="validation_error",
            title="Invalid Input",
            status=400,
            detail=str(error),
            instance=request.path,
            trace_id=getattr(g, 'request_id', None)
        )
        
        return jsonify(error_response.dict()), 400
    
    @app.errorhandler(400)
    def handle_bad_request(error):
        """Handle bad request errors"""
        error_response = ErrorResponse(
            error_type="bad_request",
            title="Bad Request",
            status=400,
            detail=str(error.description) if hasattr(error, 'description') else "Invalid request",
            instance=request.path,
            trace_id=getattr(g, 'request_id', None)
        )
        return jsonify(error_response.dict()), 400
    
    @app.errorhandler(404)
    def handle_not_found(error):
        """Handle not found errors"""
        error_response = ErrorResponse(
            error_type="not_found",
            title="Not Found",
            status=404,
            detail=f"The requested resource was not found: {request.path}",
            instance=request.path,
            trace_id=getattr(g, 'request_id', None)
        )
        return jsonify(error_response.dict()), 404
    
    @app.errorhandler(413)
    def handle_request_entity_too_large(error):
        """Handle request too large errors"""
        max_size = app.config['MAX_CONTENT_LENGTH'] / (1024 * 1024)  # Convert to MB
        error_response = ErrorResponse(
            error_type="request_too_large",
            title="Request Entity Too Large",
            status=413,
            detail=f"Request exceeds maximum size of {max_size}MB",
            instance=request.path,
            trace_id=getattr(g, 'request_id', None)
        )
        return jsonify(error_response.dict()), 413
    
    @app.errorhandler(500)
    def handle_internal_error(error):
        """Handle internal server errors"""
        logger.error(f"Internal server error: {str(error)}", exc_info=True)
        
        error_response = ErrorResponse(
            error_type="internal_error",
            title="Internal Server Error",
            status=500,
            detail="An unexpected error occurred. Please try again later.",
            instance=request.path,
            trace_id=getattr(g, 'request_id', None)
        )
        return jsonify(error_response.dict()), 500
    
    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        """Catch-all handler for unexpected exceptions"""
        logger.error(f"Unexpected error: {str(error)}", exc_info=True)
        
        error_response = ErrorResponse(
            error_type="unexpected_error",
            title="Unexpected Error",
            status=500,
            detail=str(error) if app.debug else "An unexpected error occurred",
            instance=request.path,
            trace_id=getattr(g, 'request_id', None)
        )
        return jsonify(error_response.dict()), 500


def get_analyzer(app: Flask) -> LifeStageAnalyzer:
    """Lazy load life stage analyzer"""
    if app.life_stage_analyzer is None:
        logger.info("Initializing LifeStageAnalyzer...")
        app.life_stage_analyzer = LifeStageAnalyzer(app.config['APP_CONFIG'])
    return app.life_stage_analyzer


def get_rag_engine(app: Flask) -> RAGEngine:
    """Lazy load RAG engine"""
    if app.rag_engine is None:
        logger.info("Initializing RAGEngine...")
        app.rag_engine = RAGEngine(app.config['APP_CONFIG'])
    return app.rag_engine


def register_routes(app: Flask):
    """
    Register all API routes
    
    Args:
        app: Flask application
    """
    
    @app.route('/health', methods=['GET'])
    def health_check():
        """
        Enhanced health check endpoint with dependency status
        
        Returns:
            Health check response with system status
        """
        try:
            config = app.config['APP_CONFIG']
            
            # Check dependencies
            dependencies = {}
            
            # Check vector store
            try:
                rag_engine = get_rag_engine(app)
                if rag_engine.vector_store is not None:
                    dependencies['vector_store'] = 'healthy'
                else:
                    dependencies['vector_store'] = 'unavailable'
            except Exception as e:
                logger.error(f"Vector store health check failed: {e}")
                dependencies['vector_store'] = 'unhealthy'
            
            # Check AI service
            if config.ANTHROPIC_API_KEY and config.ENABLE_AI_GUIDANCE:
                dependencies['ai_service'] = 'configured'
            else:
                dependencies['ai_service'] = 'fallback_mode'
            
            # Check scholarship data
            if config.SCHOLARSHIP_DATA_PATH.exists():
                dependencies['scholarship_data'] = 'available'
            else:
                dependencies['scholarship_data'] = 'missing'
            
            # Determine overall status
            overall_status = 'healthy'
            if dependencies.get('vector_store') == 'unhealthy' or dependencies.get('scholarship_data') == 'missing':
                overall_status = 'degraded'
            
            # Calculate uptime
            uptime = time.time() - APP_START_TIME
            
            response = HealthCheckResponse(
                status=overall_status,
                service='ShikshaSathi-AI',
                version=config.APP_VERSION,
                dependencies=dependencies,
                uptime_seconds=uptime
            )
            
            return jsonify(response.dict()), 200
            
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}", exc_info=True)
            return jsonify({'status': 'unhealthy', 'error': str(e)}), 503
    
    @app.route('/api/v1/analyze', methods=['POST'])
    def analyze_student():
        """
        Main endpoint to analyze student situation and provide scholarship guidance
        
        Request Body:
            StudentInput schema
            
        Returns:
            GuidanceResponse with analysis and recommendations
        """
        try:
            # Parse and validate input
            data = request.get_json()
            if not data:
                raise ValueError("Request body is required")
            
            student_input = StudentInput(**data)
            
            logger.info(f"[{g.request_id}] Analysis request for: {student_input.name}, Age: {student_input.age}")
            
            # Get initialized components
            life_stage_analyzer = get_analyzer(app)
            rag_engine = get_rag_engine(app)
            
            # Step 1: Analyze life stage and dropout risk
            logger.debug(f"[{g.request_id}] Analyzing life stage...")
            life_stage_analysis = life_stage_analyzer.analyze(student_input)
            
            # Step 2: Retrieve relevant scholarships using RAG
            logger.debug(f"[{g.request_id}] Retrieving scholarships...")
            scholarships = rag_engine.retrieve_scholarships(
                student_input=student_input,
                life_stage_analysis=life_stage_analysis
            )
            
            # Step 3: Generate personalized guidance
            logger.debug(f"[{g.request_id}] Generating AI guidance...")
            guidance = rag_engine.generate_guidance(
                student_input=student_input,
                life_stage_analysis=life_stage_analysis,
                scholarships=scholarships
            )
            
            # Prepare response
            response = GuidanceResponse(
                api_version=app.config['APP_CONFIG'].APP_VERSION,
                student_name=student_input.name,
                life_stage=life_stage_analysis['stage'],
                dropout_risk=life_stage_analysis['dropout_risk'],
                risk_factors=life_stage_analysis['risk_factors'],
                scholarships=scholarships,
                guidance=guidance,
                next_steps=life_stage_analysis['next_steps'],
                priority_areas=life_stage_analysis.get('priority_areas'),
                response_id=g.request_id
            )
            
            logger.info(f"[{g.request_id}] Analysis completed successfully")
            return jsonify(response.dict()), 200
            
        except ValidationError as e:
            raise  # Let error handler deal with it
        except Exception as e:
            logger.error(f"[{g.request_id}] Error processing analysis request: {str(e)}", exc_info=True)
            raise
    
    @app.route('/api/v1/scholarships/search', methods=['POST'])
    def search_scholarships():
        """
        Endpoint to search scholarships based on specific criteria
        
        Request Body:
            ScholarshipSearchRequest schema
            
        Returns:
            ScholarshipSearchResponse with matching scholarships
        """
        try:
            data = request.get_json()
            if not data:
                raise ValueError("Request body is required")
            
            search_request = ScholarshipSearchRequest(**data)
            
            logger.info(f"[{g.request_id}] Scholarship search: '{search_request.query}'")
            
            rag_engine = get_rag_engine(app)
            result = rag_engine.search_scholarships(
                query=search_request.query,
                filters=search_request.filters,
                page=search_request.page,
                page_size=search_request.page_size
            )
            
            logger.info(f"[{g.request_id}] Found {result['count']} scholarships")
            return jsonify(result), 200
            
        except ValidationError as e:
            raise
        except Exception as e:
            logger.error(f"[{g.request_id}] Error searching scholarships: {str(e)}", exc_info=True)
            raise
    
    @app.route('/api/v1/embeddings/rebuild', methods=['POST'])
    def rebuild_embeddings():
        """
        Admin endpoint to rebuild vector database from scholarship data
        
        Request Body:
            RebuildEmbeddingsRequest (optional)
            
        Returns:
            RebuildEmbeddingsResponse with rebuild statistics
        """
        try:
            data = request.get_json() or {}
            rebuild_request = RebuildEmbeddingsRequest(**data)
            
            # Simple admin key check (in production, use proper authentication)
            if rebuild_request.admin_key:
                expected_key = os.getenv('ADMIN_API_KEY')
                if expected_key and rebuild_request.admin_key != expected_key:
                    return jsonify({'error': 'Unauthorized'}), 401
            
            logger.info(f"[{g.request_id}] Starting embeddings rebuild (force={rebuild_request.force})")
            
            rag_engine = get_rag_engine(app)
            
            # Check if rebuild is necessary
            if not rebuild_request.force and rag_engine.vector_store is not None:
                logger.info("Embeddings already exist and force=False, skipping rebuild")
                return jsonify({
                    'status': 'skipped',
                    'message': 'Embeddings already exist. Use force=true to rebuild.'
                }), 200
            
            # Perform rebuild
            start_time = time.time()
            stats = rag_engine.rebuild_embeddings()
            duration = time.time() - start_time
            
            response = RebuildEmbeddingsResponse(
                status='success',
                message='Embeddings rebuilt successfully',
                scholarships_processed=stats['scholarships_processed'],
                duration_seconds=duration
            )
            
            logger.info(f"[{g.request_id}] Embeddings rebuild completed in {duration:.2f}s")
            return jsonify(response.dict()), 200
            
        except Exception as e:
            logger.error(f"[{g.request_id}] Error rebuilding embeddings: {str(e)}", exc_info=True)
            raise
    
    @app.route('/api/v1/config', methods=['GET'])
    def get_config_info():
        """
        Get non-sensitive configuration information
        
        Returns:
            Configuration summary
        """
        config = app.config['APP_CONFIG']
        summary = config.get_config_summary()
        return jsonify(summary), 200


# Create default app instance
app = create_app()


if __name__ == '__main__':
    config = app.config['APP_CONFIG']
    
    logger.info("=" * 60)
    logger.info(f"Starting {config.APP_NAME} v{config.APP_VERSION}")
    logger.info(f"Environment: {os.getenv('FLASK_ENV', 'development')}")
    logger.info(f"Debug mode: {config.DEBUG}")
    logger.info(f"Port: {config.PORT}")
    logger.info(f"AI Guidance: {'Enabled' if config.ENABLE_AI_GUIDANCE else 'Disabled'}")
    logger.info(f"Caching: {'Enabled' if config.CACHE_ENABLED else 'Disabled'}")
    logger.info("=" * 60)
    
    app.run(
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG,
        threaded=True
    )
