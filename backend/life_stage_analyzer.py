"""
Life Stage Analyzer Module
Identifies student life stage and assesses dropout risk factors
Refactored to remove bias and use configurable risk weights
"""

from typing import Dict, List, Tuple
from schemas import StudentInput, RiskFactor
from config import Config
import logging

logger = logging.getLogger(__name__)


class LifeStageAnalyzer:
    """
    Analyzes student's current life stage and identifies dropout risks
    Uses configurable weights and removes gender bias
    """
    
    def __init__(self, config: Config = None):
        """
        Initialize analyzer with optional custom configuration
        
        Args:
            config: Configuration object (defaults to global Config)
        """
        self.config = config or Config
        
        self.life_stages = {
            'primary': (5, 10),
            'middle_school': (11, 14),
            'high_school': (15, 17),
            'undergraduate': (18, 22),
            'postgraduate': (23, 30),
            'vocational': (15, 25)
        }
        
        # Education level patterns for better matching (including Hindi terms)
        self.education_patterns = {
            'primary': ['primary', 'elementary', 'class 1', 'class 2', 'class 3', 'class 4', 'class 5',
                       'kaksha 1', 'kaksha 2', 'kaksha 3', 'kaksha 4', 'kaksha 5', 'प्राथमिक'],
            'middle_school': ['middle', 'class 6', 'class 7', 'class 8', 
                             'kaksha 6', 'kaksha 7', 'kaksha 8', 'माध्यमिक'],
            'high_school': ['high', 'secondary', 'class 9', 'class 10', 'class 11', 'class 12',
                           'kaksha 9', 'kaksha 10', 'kaksha 11', 'kaksha 12', 'उच्च माध्यमिक'],
            'undergraduate': ['undergraduate', 'bachelor', 'b.tech', 'b.sc', 'b.a', 'b.com', 'btech',
                            'bsc', 'ba', 'bcom', 'college', 'degree', 'स्नातक'],
            'postgraduate': ['postgraduate', 'master', 'm.tech', 'm.sc', 'm.a', 'mtech', 'msc', 'ma',
                           'phd', 'doctorate', 'research', 'स्नातकोत्तर'],
            'vocational': ['vocational', 'iti', 'diploma', 'polytechnic', 'skill', 'training', 'व्यावसायिक']
        }
    
    def analyze(self, student_input: StudentInput) -> Dict:
        """
        Main analysis function to determine life stage and dropout risk
        
        Args:
            student_input: Validated student information
            
        Returns:
            Dictionary containing life stage, risk assessment, and recommendations
        """
        try:
            logger.info(f"Analyzing student profile: {student_input.name}, Age: {student_input.age}")
            
            # Identify life stage
            life_stage = self._identify_life_stage(
                student_input.age,
                student_input.education_level
            )
            logger.debug(f"Identified life stage: {life_stage}")
            
            # Assess dropout risk
            dropout_risk, risk_factors, risk_score = self._assess_dropout_risk(student_input)
            logger.info(f"Dropout risk: {dropout_risk} (score: {risk_score:.2f})")
            
            # Generate intervention recommendations
            interventions = self._recommend_interventions(risk_factors, life_stage)
            
            # Determine next steps
            next_steps = self._generate_next_steps(
                life_stage,
                dropout_risk,
                student_input
            )
            
            # Calculate confidence score
            confidence = self._calculate_confidence(student_input, risk_factors)
            
            result = {
                'stage': life_stage,
                'dropout_risk': dropout_risk,
                'risk_score': risk_score,
                'risk_factors': [rf.dict() for rf in risk_factors],
                'interventions': interventions,
                'next_steps': next_steps,
                'priority_areas': self._identify_priority_areas(risk_factors),
                'confidence_score': confidence
            }
            
            logger.info(f"Analysis complete for {student_input.name}")
            return result
            
        except Exception as e:
            logger.error(f"Error in life stage analysis: {str(e)}", exc_info=True)
            raise
    
    def _identify_life_stage(self, age: int, education_level: str) -> str:
        """
        Identifies the student's current life stage using pattern matching
        
        Args:
            age: Student's age
            education_level: Current education level string
            
        Returns:
            Life stage identifier
        """
        education_level_lower = education_level.lower()
        
        # Try pattern matching first (more accurate)
        for stage, patterns in self.education_patterns.items():
            if any(pattern in education_level_lower for pattern in patterns):
                logger.debug(f"Life stage '{stage}' matched by pattern")
                return stage
        
        # Fall back to age-based detection
        for stage, (min_age, max_age) in self.life_stages.items():
            if min_age <= age <= max_age:
                logger.debug(f"Life stage '{stage}' matched by age")
                return stage
        
        # Default fallback
        logger.warning(f"Could not determine life stage for age {age}, education '{education_level}'. Using 'high_school' as default.")
        return 'high_school'
    
    def _assess_dropout_risk(self, student: StudentInput) -> Tuple[str, List[RiskFactor], float]:
        """
        Assesses dropout risk based on multiple factors using configurable weights
        
        IMPORTANT: Removed gender-based automatic risk scoring to eliminate bias.
        Gender is only considered in context of documented barriers (e.g., early marriage pressure).
        
        Args:
            student: Student information
            
        Returns:
            Tuple of (risk_level, risk_factors_list, risk_score)
        """
        risk_score = 0.0
        identified_risks: List[RiskFactor] = []
        
        # Get risk weights from config
        weights = self.config.RISK_WEIGHTS
        max_score_per_category = 25  # Each category can contribute up to 25 points
        
        # === FINANCIAL RISK FACTORS ===
        financial_score = 0
        if student.family_income and student.family_income.lower() in ['below poverty line', 'low']:
            financial_score = 20
            identified_risks.append(RiskFactor(
                category='financial',
                factor='Low family income',
                severity='high',
                score=20,
                explanation=f"Family income is {student.family_income}, which significantly increases financial stress and dropout risk"
            ))
        elif student.family_income and student.family_income.lower() == 'middle':
            financial_score = 5
            identified_risks.append(RiskFactor(
                category='financial',
                factor='Moderate family income',
                severity='low',
                score=5,
                explanation="Middle-income families may still face financial challenges for education expenses"
            ))
        
        risk_score += financial_score * weights['financial']
        
        # === SOCIAL/SYSTEMIC RISK FACTORS ===
        social_score = 0
        
        # Caste-based systemic barriers (not individual deficit, but systemic inequality)
        if student.caste and student.caste.upper() in ['SC', 'ST']:
            social_score += 15
            identified_risks.append(RiskFactor(
                category='social',
                factor='Systemic barriers for marginalized communities',
                severity='high',
                score=15,
                explanation="SC/ST communities face historical and systemic educational barriers. However, targeted scholarships are available."
            ))
        elif student.caste and student.caste.upper() == 'OBC':
            social_score += 8
            identified_risks.append(RiskFactor(
                category='social',
                factor='Moderate systemic barriers',
                severity='medium',
                score=8,
                explanation="OBC students may face some systemic challenges but have access to specific support schemes"
            ))
        
        risk_score += min(social_score, max_score_per_category) * weights['social']
        
        # === ACADEMIC RISK FACTORS ===
        academic_score = 0
        if student.academic_performance and student.academic_performance.lower() in ['poor', 'below average']:
            academic_score = 15
            identified_risks.append(RiskFactor(
                category='academic',
                factor='Below average academic performance',
                severity='high',
                score=15,
                explanation="Academic struggles may indicate need for additional support and tutoring resources"
            ))
        elif student.academic_performance and student.academic_performance.lower() == 'average':
            academic_score = 5
            identified_risks.append(RiskFactor(
                category='academic',
                factor='Average academic performance',
                severity='low',
                score=5,
                explanation="Average performance is acceptable but improvement programs could help"
            ))
        
        risk_score += academic_score * weights['academic']
        
        # === GEOGRAPHICAL RISK FACTORS ===
        geographical_score = 0
        if student.location and any(term in student.location.lower() for term in ['rural', 'village', 'remote']):
            geographical_score = 12
            identified_risks.append(RiskFactor(
                category='geographical',
                factor='Rural or remote location',
                severity='medium',
                score=12,
                explanation="Rural areas may have limited access to quality education infrastructure and resources"
            ))
        
        risk_score += geographical_score * weights['geographical']
        
        # === HEALTH/DISABILITY RISK FACTORS ===
        health_score = 0
        if student.disability_status and student.disability_status.lower() == 'yes':
            health_score = 12
            severity = 'high' if not student.disability_details else 'medium'
            identified_risks.append(RiskFactor(
                category='health',
                factor='Disability requiring special support',
                severity=severity,
                score=12,
                explanation=f"Students with disabilities need specialized support and accommodations. Details: {student.disability_details or 'Not specified'}"
            ))
        
        risk_score += health_score * weights['health']
        
        # === CONTEXTUAL GENDER-RELATED RISKS ===
        # NOTE: We do NOT add automatic risk for being female.
        # We only flag if there are specific concerns mentioned in specific_needs
        if student.gender.lower() == 'female' and student.specific_needs:
            specific_needs_lower = student.specific_needs.lower()
            gender_related_concerns = any(term in specific_needs_lower for term in 
                                         ['marriage', 'family pressure', 'safety', 'harassment', 'discrimination'])
            
            if gender_related_concerns:
                social_score += 10
                identified_risks.append(RiskFactor(
                    category='social',
                    factor='Gender-related educational barriers',
                    severity='medium',
                    score=10,
                    explanation="Specific gender-related concerns mentioned that may affect education continuity"
                ))
                # Adjust total risk score
                risk_score += 10 * weights['social']
        
        # Normalize risk score to 0-100 range
        risk_score = min(risk_score, 100)
        
        # Determine risk level based on thresholds
        thresholds = self.config.RISK_THRESHOLDS
        if risk_score >= thresholds['critical']:
            risk_level = 'critical'
        elif risk_score >= thresholds['high']:
            risk_level = 'high'
        elif risk_score >= thresholds['medium']:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        logger.debug(f"Risk assessment: {len(identified_risks)} factors identified, total score: {risk_score:.2f}")
        return risk_level, identified_risks, risk_score
    
    def _recommend_interventions(self, risk_factors: List[RiskFactor], life_stage: str) -> List[str]:
        """
        Recommends specific interventions based on identified risks
        
        Args:
            risk_factors: List of identified risk factors
            life_stage: Current life stage
            
        Returns:
            List of intervention recommendations
        """
        interventions = []
        categories_seen = set()
        
        for risk in risk_factors:
            category = risk.category
            
            # Avoid duplicate interventions for the same category
            if category in categories_seen:
                continue
            categories_seen.add(category)
            
            if category == 'financial':
                interventions.append("🎓 Apply for financial scholarships and fee waivers immediately")
                interventions.append("💰 Explore government welfare schemes and education loans with subsidies")
                
            elif category == 'academic':
                interventions.append("📚 Enroll in free remedial coaching or online tutoring programs")
                interventions.append("👨‍🏫 Seek academic counseling and mentorship from teachers")
                
            elif category == 'geographical':
                interventions.append("🏠 Apply for hostel or accommodation scholarships")
                interventions.append("🚌 Look for transportation assistance programs or relocate closer to school")
                
            elif category == 'health':
                interventions.append("♿ Access disability-specific scholarships (AICTE Saksham, Pragati)")
                interventions.append("🏥 Connect with special education resources and support groups")
                
            elif category == 'social':
                interventions.append("🤝 Join community support groups and mentorship programs")
                interventions.append("💬 Access counseling services for social and emotional challenges")
        
        # Add stage-specific interventions
        if life_stage in ['primary', 'middle_school']:
            interventions.append("🍽️ Ensure enrollment in mid-day meal scheme")
        
        return interventions[:6]  # Return top 6 most relevant interventions
    
    def _generate_next_steps(self, life_stage: str, dropout_risk: str, student: StudentInput) -> List[str]:
        """
        Generates actionable next steps for the student
        
        Args:
            life_stage: Current life stage
            dropout_risk: Assessed risk level
            student: Student information
            
        Returns:
            List of actionable next steps
        """
        next_steps = []
        
        # Immediate action based on risk level
        if dropout_risk in ['critical', 'high']:
            next_steps.append("🚨 URGENT: Apply for emergency financial assistance within 7 days")
            next_steps.append("📞  Contact school counselor or District Education Officer immediately")
        
        # Stage-specific guidance
        if life_stage == 'primary':
            next_steps.append("📖 Ensure enrollment in free textbook and uniform schemes")
            next_steps.append("🍽️ Register for mid-day meal program if not already enrolled")
            
        elif life_stage == 'middle_school':
            next_steps.append("🌐 Explore state government scholarship portals for your state")
            next_steps.append("🏫 Join after-school support programs if available in your area")
            
        elif life_stage == 'high_school':
            next_steps.append("✅ Register on National Scholarship Portal (scholarships.gov.in)")
            next_steps.append("📄 Prepare documents: Income certificate, caste certificate (if applicable), Aadhar, marksheets")
            next_steps.append("💯 Apply for board exam fee waivers if eligible")
            
        elif life_stage == 'undergraduate':
            next_steps.append("🎓 Apply for central government undergraduate scholarships (Central Sector Scheme)")
            next_steps.append("🏦 Explore education loans with interest subsidies for economicallyweaker sections")
            next_steps.append("🔬 Look for internship-cum-scholarship programs in your field")
            
        elif life_stage == 'postgraduate':
            next_steps.append("🔬 Apply for UGC/CSIR NET fellowships and research grants")
            next_steps.append("🏛️ Look for university-specific merit scholarships and teaching assistantships")
            next_steps.append("🌍 Explore international scholarship opportunities")
        
        elif life_stage == 'vocational':
            next_steps.append("🛠️ Apply for skill development scholarships (PMKVY, NSDC)")
            next_steps.append("🏭 Look for apprenticeship programs with stipends")
        
        # Add document preparation step
        if dropout_risk in ['medium', 'high', 'critical']:
            next_steps.append("📋 Keep all documents ready: Aadhar, income certificate, caste certificate, bank account, marksheets")
        
        # Add language-specific help if preferred language is not English
        if student.preferred_language and student.preferred_language != 'en':
            next_steps.append(f"🌐 Seek assistance in your preferred language ({student.preferred_language}) from local NGOs or helplines")
        
        return next_steps
    
    def _identify_priority_areas(self, risk_factors: List[RiskFactor]) -> List[str]:
        """
        Identifies priority areas requiring immediate attention
        
        Args:
            risk_factors: List of identified risk factors
            
        Returns:
            List of priority areas sorted by importance
        """
        # Count risks by category and sum their scores
        category_priority: Dict[str, float] = {}
        
        for risk in risk_factors:
            category = risk.category
            if category not in category_priority:
                category_priority[category] = 0
            category_priority[category] += risk.score
        
        # Sort by total score (higher score = higher priority)
        sorted_categories = sorted(category_priority.items(), key=lambda x: x[1], reverse=True)
        
        # Map to human-readable priority areas
        area_mapping = {
            'financial': 'Financial Support & Scholarships',
            'academic': 'Academic Improvement & Tutoring',
            'social': 'Social & Emotional Support',
            'geographical': 'Access & Infrastructure',
            'health': 'Health & Disability Support',
            'family': 'Family Support Services'
        }
        
        priority_areas = []
        for category, score in sorted_categories[:3]:  # Top 3 priorities
            if category in area_mapping:
                priority_areas.append(area_mapping[category])
        
        return priority_areas
    
    def _calculate_confidence(self, student: StudentInput, risk_factors: List[RiskFactor]) -> float:
        """
        Calculate confidence score for the analysis based on data completeness
        
        Args:
            student: Student information
            risk_factors: Identified risk factors
            
        Returns:
            Confidence score between 0 and 1
        """
        # Count filled vs total fields
        filled_fields = 0
        total_optional_fields = 7  # caste, disability, academic_performance, specific_needs, phone, email, disability_details
        
        if student.caste:
            filled_fields += 1
        if student.disability_status:
            filled_fields += 1
        if student.academic_performance:
            filled_fields += 1
        if student.specific_needs:
            filled_fields += 1
        if student.phone_number:
            filled_fields += 1
        if student.email:
            filled_fields += 1
        if student.disability_details:
            filled_fields += 1
        
        # Base confidence from data completeness
        data_completeness_score = filled_fields / total_optional_fields
        
        # Adjust based on risk factors identified
        risk_clarity_score = min(len(risk_factors) / 3, 1.0)  # Max confidence when 3+ risk factors identified
        
        # Weighted average
        confidence = (data_completeness_score * 0.6) + (risk_clarity_score * 0.4)
        
        return round(confidence, 2)
