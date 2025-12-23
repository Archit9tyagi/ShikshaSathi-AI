"""
RAG Engine Module
Manages Retrieval-Augmented Generation for scholarship matching and guidance
Refactored with async operations, caching, retry logic, and externalized prompts
"""

import os
import time
import asyncio
from typing import List, Dict, Optional
from functools import lru_cache
import pandas as pd
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
import anthropic
from anthropic import APIError, APITimeoutError, RateLimitError
import logging
import hashlib
import json

from config import Config
from schemas import StudentInput, Scholarship

logger = logging.getLogger(__name__)


class RAGEngine:
    """
    Handles scholarship retrieval and AI-powered guidance generation
    with caching, retry logic, and performance optimizations
    """
    
    def __init__(self, config: Config = None):
        """
        Initialize RAG engine with configuration
        
        Args:
            config: Configuration object (defaults to global Config)
        """
        self.config = config or Config
        self.data_path = self.config.SCHOLARSHIP_DATA_PATH
        self.embeddings_path = self.config.VECTOR_STORE_PATH
        
        # Cache for query results (in-memory for now, can be extended to Redis)
        self._query_cache: Dict[str, any] = {}
        self._cache_ttl = self.config.CACHE_DEFAULT_TIMEOUT
        
        # Initialize embeddings model
        logger.info(f"Loading embeddings model: {self.config.EMBEDDINGS_MODEL}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.config.EMBEDDINGS_MODEL,
            model_kwargs={'device': 'cpu'},  # Can be changed to 'cuda' if GPU available
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # Initialize vector store
        self.vector_store = None
        self._load_or_create_vector_store()
        
        # Initialize Anthropic client
        if self.config.ANTHROPIC_API_KEY:
            self.client = anthropic.Anthropic(
                api_key=self.config.ANTHROPIC_API_KEY,
                timeout=self.config.AI_TIMEOUT_SECONDS
            )
            logger.info("Anthropic client initialized successfully")
        else:
            logger.warning("ANTHROPIC_API_KEY not found. AI guidance will use fallback mode.")
            self.client = None
        
        # Load prompt templates
        self.prompt_templates = self._load_prompt_templates()
    
    def _load_prompt_templates(self) -> Dict[str, str]:
        """
        Load prompt templates from file or use defaults
        
        Returns:
            Dictionary of prompt templates
        """
        # Default templates (can be externalized to JSON/YAML later)
        return {
            'guidance': """You are ShikshaSathi, an empathetic and knowledgeable AI education counselor helping Indian students access scholarships and overcome educational barriers.

**Student Profile:**
- Name: {student_name}
- Age: {age}
- Education: {education_level}
- Location: {location}
- Family Income: {family_income}
- Caste Category: {caste}

**Current Situation:**
- Life Stage: {life_stage}
- Dropout Risk Level: {dropout_risk}
- Risk Score: {risk_score}/100
- Key Challenges: {risk_factors}
- Priority Areas: {priority_areas}

**Top Matching Scholarships:**
{scholarship_context}

**Your Task:**
Provide warm, personalized, and actionable guidance (2-3 paragraphs) that:
1. Acknowledges {student_name}'s specific situation with genuine empathy and encouragement
2. Highlights the TOP 2 most relevant scholarships with specific details (benefits, deadlines)
3. Provides clear, step-by-step actions they can take THIS WEEK
4. Addresses their biggest risk factor directly with practical solutions
5. Ends with realistic hope and motivation

**Important Guidelines:**
- Use simple, conversational Hindi-English mix if appropriate for the audience
- Be specific about deadlines, amounts, and document requirements
- Mention NSP (National Scholarship Portal) registration if relevant
- If dropout risk is HIGH or CRITICAL, emphasize urgency and provide immediate support options
- Acknowledge systemic barriers without being patronizing

Write in a supportive, encouraging tone. Be their advocate and guide.""",
            
            'fallback_guidance': """Hello {student_name},

Based on your profile, we have identified {scholarship_count} scholarship opportunities that match your situation.

{risk_warning}

**Your Top Matching Scholarship:**
{top_scholarship}

**Immediate Action Steps:**
1. Register on the National Scholarship Portal (scholarships.gov.in) if you haven't already
2. Start gathering required documents:
   - Aadhar card
   - Income certificate from Tehsildar/Revenue Officer
   - {additional_documents}
   - Recent passport-size photographs
   - Bank account details (in your name or parent's name)

3. Contact your school/college office for assistance with:
   - Income certificate application
   - Document verification
   - Application form filling

**Important Deadlines:**
Most scholarships have deadlines between September-November. Start your application process immediately to avoid missing deadlines.

**Support Resources:**
- National Scholarship Portal Helpline: 0120-6619540
- Email: helpdesk@nsp.gov.in
- Your District Education Officer can provide local guidance

Remember, education is your fundamental right. These scholarships exist specifically to support students like you. Don't hesitate to apply - you deserve this support!

{additional_message}

Best wishes for your educational journey!
"""}
    
    def _load_or_create_vector_store(self):
        """
        Loads existing vector store or creates new one from scholarship data
        """
        try:
            # Try to load existing vector store
            if self.embeddings_path.exists() and any(self.embeddings_path.iterdir()):
                logger.info("Loading existing vector store...")
                self.vector_store = Chroma(
                    persist_directory=str(self.embeddings_path),
                    embedding_function=self.embeddings
                )
                collection_count = self.vector_store._collection.count()
                logger.info(f"Vector store loaded successfully with {collection_count} documents")
            else:
                logger.info("No existing vector store found. Creating new one...")
                self.rebuild_embeddings()
                
        except Exception as e:
            logger.error(f"Error loading vector store: {str(e)}", exc_info=True)
            raise
    
    def rebuild_embeddings(self) -> Dict[str, any]:
        """
        Rebuilds vector database from scholarship CSV data
        
        Returns:
            Dictionary with rebuild statistics
        """
        start_time = time.time()
        
        try:
            logger.info("Rebuilding embeddings from scholarship data...")
            
            # Load scholarship data
            if not self.data_path.exists():
                logger.warning(f"Scholarship data not found at {self.data_path}")
                self._create_sample_data()
            
            df = pd.read_csv(self.data_path)
            logger.info(f"Loaded {len(df)} scholarships from dataset")
            
            # Convert scholarships to documents
            documents = []
            for idx, row in df.iterrows():
                # Create rich text representation for better semantic search
                content = f"""
Scholarship: {row['scholarship_name']}

Eligibility Criteria: {row['eligibility']}
Education Level: {row['education_level']}
Category: {row['category']}
Financial Benefits: {row['benefits']}
Application Deadline: {row['deadline']}

How to Apply: {row['application_process']}

Geographic Scope: {row.get('state', 'All India')}
Gender Eligibility: {row.get('gender', 'All')}
Caste/Category Eligibility: {row.get('caste', 'All')}
Income Limit: {row.get('income_limit', 'Not specified')}

Official Application Link: {row['official_link']}
                """.strip()
                
                metadata = {
                    'scholarship_name': row['scholarship_name'],
                    'education_level': row['education_level'],
                    'category': row['category'],
                    'state': row.get('state', 'All India'),
                    'deadline': row['deadline'],
                    'benefits': row['benefits'],
                    'caste': row.get('caste', 'All'),
                    'income_limit': row.get('income_limit', 'Not specified'),
                    'application_url': row.get('official_link', '')
                }
                
                documents.append(Document(page_content=content, metadata=metadata))
            
            # Create vector store with persistence
            logger.info("Creating vector embeddings...")
            self.vector_store = Chroma.from_documents(
                documents=documents,
                embedding=self.embeddings,
                persist_directory=str(self.embeddings_path)
            )
            
            duration = time.time() - start_time
            logger.info(f"Vector store created successfully with {len(documents)} scholarships in {duration:.2f} seconds")
            
            return {
                'scholarships_processed': len(documents),
                'duration_seconds': duration,
                'status': 'success'
            }
            
        except Exception as e:
            logger.error(f"Error rebuilding embeddings: {str(e)}", exc_info=True)
            raise
    
    def _create_sample_data(self):
        """
        Creates sample scholarship data for demonstration/testing
        This is the same as in the original but kept for compatibility
        """
        logger.info("Creating sample scholarship data...")
        sample_scholarships = [
            {
                'scholarship_name': 'National Means Cum Merit Scholarship',
                'eligibility': 'Students in Class 9-12 with family income below 1.5 lakh per annum',
                'education_level': 'High School',
                'category': 'Merit-cum-Means',
                'benefits': 'Rs 12,000 per year',
                'deadline': '31st October every year',
                'application_process': 'Apply through NSP portal with income certificate',
                'state': 'All India',
                'gender': 'All',
                'caste': 'All',
                'income_limit': '1.5 lakh per annum',
                'official_link': 'https://scholarships.gov.in'
            },
            {
                'scholarship_name': 'Post Matric Scholarship for SC Students',
                'eligibility': 'SC students pursuing post-matriculation studies',
                'education_level': 'Undergraduate, Postgraduate',
                'category': 'Social Welfare',
                'benefits': 'Maintenance allowance and fee reimbursement',
                'deadline': '30th November every year',
                'application_process': 'Apply through state NSP portal with caste certificate',
                'state': 'All India',
                'gender': 'All',
                'caste': 'SC',
                'income_limit': '2.5 lakh per annum',
                'official_link': 'https://scholarships.gov.in'
            },
            # Add more samples as needed
        ]
        
        df = pd.DataFrame(sample_scholarships)
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(self.data_path, index=False)
        logger.info(f"Created sample scholarship data at {self.data_path}")
    
    def _generate_cache_key(self, *args, **kwargs) -> str:
        """Generate cache key from arguments"""
        key_data = str(args) + str(sorted(kwargs.items()))
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[any]:
        """Get value from cache if exists and not expired"""
        if not self.config.CACHE_ENABLED:
            return None
        
        if cache_key in self._query_cache:
            cached_data, timestamp = self._query_cache[cache_key]
            if time.time() - timestamp < self._cache_ttl:
                logger.debug(f"Cache hit for key: {cache_key[:16]}...")
                return cached_data
            else:
                # Expired, remove from cache
                del self._query_cache[cache_key]
        
        return None
    
    def _set_in_cache(self, cache_key: str, value: any):
        """Store value in cache with timestamp"""
        if self.config.CACHE_ENABLED:
            self._query_cache[cache_key] = (value, time.time())
            logger.debug(f"Cached value for key: {cache_key[:16]}...")
    
    def retrieve_scholarships(
        self,
        student_input: StudentInput,
        life_stage_analysis: Dict,
        top_k: Optional[int] = None
    ) -> List[Dict]:
        """
        Retrieves relevant scholarships using vector similarity search with caching
        
        Args:
            student_input: Student information
            life_stage_analysis: Life stage analysis results
            top_k: Number of scholarships to retrieve (defaults to config value)
            
        Returns:
            List of relevant scholarships with metadata
        """
        if top_k is None:
            top_k = self.config.TOP_K_SCHOLARSHIPS
        
        try:
            # Generate cache key
            cache_key = self._generate_cache_key(
                student_input.dict(),
                life_stage_analysis.get('stage'),
                life_stage_analysis.get('dropout_risk'),
                top_k
            )
            
            # Check cache
            cached_result = self._get_from_cache(cache_key)
            if cached_result is not None:
                logger.info("Retrieved scholarships from cache")
                return cached_result
            
            # Build comprehensive search query
            query = self._build_search_query(student_input, life_stage_analysis)
            
            logger.info(f"Searching for top {top_k} scholarships...")
            logger.debug(f"Search query: {query[:200]}...")
            
            # Perform similarity search
            results = self.vector_store.similarity_search_with_score(query, k=top_k * 2)  # Get extra for filtering
            
            # Format and filter results
            scholarships = []
            for doc, score in results:
                # Convert distance to similarity score (lower distance = higher similarity)
                relevance_score = max(0, min(1, 1 - (score / 2)))  # Normalize to 0-1
                
                # Filter by minimum threshold
                if relevance_score < self.config.SIMILARITY_THRESHOLD:
                    continue
                
                scholarship = {
                    'name': doc.metadata.get('scholarship_name', 'Unknown'),
                    'education_level': doc.metadata.get('education_level', ''),
                    'category': doc.metadata.get('category', ''),
                    'benefits': doc.metadata.get('benefits', ''),
                    'deadline': doc.metadata.get('deadline', ''),
                    'relevance_score': float(relevance_score),
                    'content': doc.page_content,
                    'application_url': doc.metadata.get('application_url', ''),
                }
                scholarships.append(scholarship)
                
                if len(scholarships) >= top_k:
                    break
            
            logger.info(f"Retrieved {len(scholarships)} relevant scholarships")
            
            # Cache the results
            self._set_in_cache(cache_key, scholarships)
            
            return scholarships
            
        except Exception as e:
            logger.error(f"Error retrieving scholarships: {str(e)}", exc_info=True)
            return []
    
    def _build_search_query(self, student: StudentInput, life_stage_analysis: Dict) -> str:
        """
        Build optimized search query for vector similarity
        
        Args:
            student: Student information
            life_stage_analysis: Analysis results
            
        Returns:
            Formatted search query string
        """
        query_parts = []
        
        # Education level is most important
        query_parts.append(f"Education level: {student.education_level}")
        query_parts.append(f"Life stage: {life_stage_analysis.get('stage', '')}")
        
        # Financial criteria
        query_parts.append(f"Family income: {student.family_income}")
        
        # Category-based criteria
        if student.caste and student.caste != 'General':
            query_parts.append(f"Caste category: {student.caste}")
        
        # Location
        if 'rural' in student.location.lower() or 'village' in student.location.lower():
            query_parts.append("Rural area student")
        
        # Extract state if mentioned
        indian_states = ['uttar pradesh', 'maharashtra', 'bihar', 'west bengal', 'karnataka', 
                        'gujarat', 'rajasthan', 'tamil nadu', 'madhya pradesh', 'punjab']
        for state in indian_states:
            if state in student.location.lower():
                query_parts.append(f"State: {state.title()}")
                break
        
        # Gender
        if student.gender.lower() == 'female':
            query_parts.append("Girl child education scholarships")
        
        # Disability
        if student.disability_status == 'Yes':
            query_parts.append("Disability support scholarships")
        
        # Priority areas
        priority_areas = life_stage_analysis.get('priority_areas', [])
        if priority_areas:
            query_parts.append(f"Priority: {', '.join(priority_areas)}")
        
        return ". ".join(query_parts)
    
    def search_scholarships(self, query: str, filters: Optional[Dict] = None, page: int = 1, page_size: int = 10) -> Dict:
        """
        Searches scholarships based on text query and optional filters
        
        Args:
            query: Search query text
            filters: Optional metadata filters
            page: Page number for pagination
            page_size: Results per page
            
        Returns:
            Dictionary with scholarships and pagination metadata
        """
        try:
            # Calculate offset
            offset = (page - 1) * page_size
            
            # Get more results than needed for filtering
            results = self.vector_store.similarity_search(query, k=page_size * 3)
            
            scholarships = []
            for doc in results:
                scholarship = {
                    'name': doc.metadata.get('scholarship_name', 'Unknown'),
                    'education_level': doc.metadata.get('education_level', ''),
                    'category': doc.metadata.get('category', ''),
                    'benefits': doc.metadata.get('benefits', ''),
                    'deadline': doc.metadata.get('deadline', ''),
                    'state': doc.metadata.get('state', ''),
                    'content': doc.page_content,
                    'application_url': doc.metadata.get('application_url', '')
                }
                
                # Apply filters if provided
                if filters:
                    matches = True
                    for key, value in filters.items():
                        if key in scholarship and value.lower() not in scholarship[key].lower():
                            matches = False
                            break
                    if not matches:
                        continue
                
                scholarships.append(scholarship)
            
            # Paginate
            total_count = len(scholarships)
            paginated_scholarships = scholarships[offset:offset + page_size]
            
            return {
                'count': total_count,
                'page': page,
                'page_size': page_size,
                'total_pages': (total_count + page_size - 1) // page_size,
                'scholarships': paginated_scholarships
            }
            
        except Exception as e:
            logger.error(f"Error searching scholarships: {str(e)}", exc_info=True)
            return {'count': 0, 'page': page, 'page_size': page_size, 'total_pages': 0, 'scholarships': []}
    
    def generate_guidance(
        self,
        student_input: StudentInput,
        life_stage_analysis: Dict,
        scholarships: List[Dict]
    ) -> str:
        """
        Generates personalized AI guidance using Claude with retry logic
        
        Args:
            student_input: Student information
            life_stage_analysis: Analysis results
            scholarships: Matched scholarships
            
        Returns:
            Personalized guidance text
        """
        try:
            if not self.client or not self.config.ENABLE_AI_GUIDANCE:
                logger.info("AI guidance disabled or client not available, using fallback")
                return self._generate_fallback_guidance(student_input, life_stage_analysis, scholarships)
            
            # Prepare scholarship context
            scholarship_context = self._format_scholarship_context(scholarships[:3])
            
            # Prepare risk factors summary
            risk_factors_text = ", ".join([rf.get('factor', '') for rf in life_stage_analysis.get('risk_factors', [])])
            priority_areas_text = ", ".join(life_stage_analysis.get('priority_areas', []))
            
            # Format prompt
            prompt = self.prompt_templates['guidance'].format(
                student_name=student_input.name,
                age=student_input.age,
                education_level=student_input.education_level,
                location=student_input.location,
                family_income=student_input.family_income,
                caste=student_input.caste or 'Not specified',
                life_stage=life_stage_analysis['stage'].replace('_', ' ').title(),
                dropout_risk=life_stage_analysis['dropout_risk'].upper(),
                risk_score=life_stage_analysis.get('risk_score', 0),
                risk_factors=risk_factors_text,
                priority_areas=priority_areas_text,
                scholarship_context=scholarship_context
            )
            
            # Make API call with retry logic
            guidance = self._call_anthropic_with_retry(prompt)
            
            logger.info(f"Generated AI guidance successfully ({len(guidance)} chars)")
            return guidance
            
        except Exception as e:
            logger.error(f"Error generating AI guidance: {str(e)}", exc_info=True)
            return self._generate_fallback_guidance(student_input, life_stage_analysis, scholarships)
    
    def _call_anthropic_with_retry(self, prompt: str) -> str:
        """
        Call Anthropic API with exponential backoff retry logic
        
        Args:
            prompt: The prompt to send
            
        Returns:
            Generated text
        """
        max_retries = self.config.AI_MAX_RETRIES
        retry_delay = self.config.AI_RETRY_DELAY
        
        for attempt in range(max_retries):
            try:
                logger.debug(f"Calling Anthropic API (attempt {attempt + 1}/{max_retries})")
                
                message = self.client.messages.create(
                    model=self.config.CLAUDE_MODEL,
                    max_tokens=self.config.MAX_TOKENS,
                    temperature=self.config.TEMPERATURE,
                    messages=[{"role": "user", "content": prompt}]
                )
                
                return message.content[0].text
                
            except RateLimitError as e:
                logger.warning(f"Rate limit hit, attempt {attempt + 1}/{max_retries}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    raise
            
            except APITimeoutError as e:
                logger.warning(f"API timeout, attempt {attempt + 1}/{max_retries}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                else:
                    raise
            
            except APIError as e:
                logger.error(f"Anthropic API error: {str(e)}")
                raise
        
        raise Exception("Failed to get response from Anthropic after retries")
    
    def _format_scholarship_context(self, scholarships: List[Dict]) -> str:
        """
        Format scholarships for inclusion in AI prompt
        
        Args:
            scholarships: List of scholarship dictionaries
            
        Returns:
            Formatted text
        """
        if not scholarships:
            return "No specific scholarships matched. General scholarship search recommended."
        
        context_parts = []
        for i, s in enumerate(scholarships, 1):
            context_parts.append(f"""
{i}. **{s['name']}**
   - Benefits: {s['benefits']}
   - Deadline: {s['deadline']}
   - Relevance: {int(s['relevance_score'] * 100)}%
   - Key Details: {s['content'][:300]}...
            """.strip())
        
        return "\n\n".join(context_parts)
    
    def _generate_fallback_guidance(
        self,
        student_input: StudentInput,
        life_stage_analysis: Dict,
        scholarships: List[Dict]
    ) -> str:
        """
        Generates basic guidance without AI when API is unavailable
        
        Args:
            student_input: Student information
            life_stage_analysis: Analysis results
            scholarships: Matched scholarships
            
        Returns:
            Fallback guidance text
        """
        # Determine risk warning
        risk_level = life_stage_analysis.get('dropout_risk', 'medium')
        risk_warning = ""
        if risk_level in ['critical', 'high']:
            risk_warning = f"⚠️ **IMPORTANT**: Your current situation requires immediate attention. Your dropout risk is assessed as {risk_level.upper()}. Please prioritize applying for financial assistance programs.\n"
        
        # Format top scholarship
        top_scholarship = "Please search on the National Scholarship Portal for relevant schemes."
        if scholarships:
            top_scholarship = f"""**{scholarships[0]['name']}**
- Benefits: {scholarships[0]['benefits']}
- Deadline: {scholarships[0]['deadline']}
- How to Apply: Visit {scholarships[0].get('application_url', 'National Scholarship Portal')}
"""
        
        # Determine additional documents based on student profile
        additional_docs = []
        if student_input.caste and student_input.caste != 'General':
            additional_docs.append(f"{student_input.caste} certificate from competent authority")
        if student_input.disability_status == 'Yes':
            additional_docs.append("Disability certificate (minimum 40% disability)")
        
        additional_documents = "\n   - ".join(additional_docs) if additional_docs else "Caste/category certificate (if applicable)"
        
        # Additional message based on priority areas
        additional_message = ""
        priority_areas = life_stage_analysis.get('priority_areas', [])
        if 'Academic' in str(priority_areas):
            additional_message += "\n💡 **Academic Support**: Consider joining free tutoring programs or online learning platforms like DIKSHA, SWAYAM for additional support."
        
        guidance = self.prompt_templates['fallback_guidance'].format(
            student_name=student_input.name,
            scholarship_count=len(scholarships),
            risk_warning=risk_warning,
            top_scholarship=top_scholarship,
            additional_documents=additional_documents,
            additional_message=additional_message
        )
        
        return guidance
