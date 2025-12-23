"""
Unit tests for LifeStageAnalyzer
"""

import pytest
from backend.life_stage_analyzer import LifeStageAnalyzer
from backend.config import TestingConfig


class TestLifeStageAnalyzer:
    """Test LifeStageAnalyzer functionality"""
    
    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance"""
        return LifeStageAnalyzer(TestingConfig)
    
    def test_identify_life_stage_primary(self, analyzer):
        """Test primary education stage identification"""
        stage = analyzer._identify_life_stage(8, 'Class 3')
        assert stage == 'primary'
        
        stage = analyzer._identify_life_stage(7, 'Elementary School')
        assert stage == 'primary'
    
    def test_identify_life_stage_high_school(self, analyzer):
        """Test high school stage identification"""
        stage = analyzer._identify_life_stage(16, 'Class 10')
        assert stage == 'high_school'
        
        stage = analyzer._identify_life_stage(17, 'Class 12')
        assert stage == 'high_school'
    
    def test_identify_life_stage_undergraduate(self, analyzer):
        """Test undergraduate stage identification"""
        stage = analyzer._identify_life_stage(19, 'B.Tech 1st Year')
        assert stage == 'undergraduate'
        
        stage = analyzer._identify_life_stage(20, 'Bachelor of Science')
        assert stage == 'undergraduate'
    
    def test_identify_life_stage_hindi_patterns(self, analyzer):
        """Test Hindi language pattern matching"""
        stage = analyzer._identify_life_stage(10, 'kaksha 5')
        assert stage == 'primary'
        
        stage = analyzer._identify_life_stage(15, 'kaksha 10')
        assert stage == 'high_school'
    
    def test_assess_dropout_risk_low(self, analyzer, sample_student_input):
        """Test low dropout risk assessment"""
        # Modify to low risk profile
        sample_student_input.family_income = 'Middle'
        sample_student_input.academic_performance = 'Good'
        sample_student_input.caste = 'General'
        
        risk_level, risk_factors, risk_score = analyzer._assess_dropout_risk(sample_student_input)
        
        assert risk_level in ['low', 'medium']
        assert risk_score < 30
    
    def test_assess_dropout_risk_high(self, analyzer, sample_student_input):
        """Test high dropout risk assessment"""
        # Modify to high risk profile
        sample_student_input.family_income = 'Below Poverty Line'
        sample_student_input.academic_performance = 'Poor'
        sample_student_input.caste = 'SC'
        sample_student_input.location = 'Rural Remote Village'
        
        risk_level, risk_factors, risk_score = analyzer._assess_dropout_risk(sample_student_input)
        
        assert risk_level in ['high', 'critical']
        assert risk_score >= 30
        assert len(risk_factors) >= 2
    
    def test_no_gender_bias_in_risk_assessment(self, analyzer):
        """CRITICAL TEST: Verify no automatic gender bias in risk scoring"""
        from backend.schemas import StudentInput
        
        # Create identical profiles except for gender
        male_student = StudentInput(
            name='Male Student',
            age=16,
            gender='Male',
            education_level='Class 10',
            location='Mumbai',
            family_income='Middle',
            academic_performance='Good'
        )
        
        female_student = StudentInput(
            name='Female Student',
            age=16,
            gender='Female',
            education_level='Class 10',
            location='Mumbai',
            family_income='Middle',
            academic_performance='Good'
        )
        
        male_level, male_factors, male_score = analyzer._assess_dropout_risk(male_student)
        female_level, female_factors, female_score = analyzer._assess_dropout_risk(female_student)
        
        # Scores should be equal when profiles are identical
        # (Previously, female would get automatic +8 points)
        assert male_score == female_score, "Gender should not automatically affect risk score"
        assert male_level == female_level
    
    def test_financial_risk_scoring(self, analyzer, sample_student_input):
        """Test financial risk scoring"""
        sample_student_input.family_income = 'Below Poverty Line'
        
        _, risk_factors, _ = analyzer._assess_dropout_risk(sample_student_input)
        
        # Should have financial risk factor
        financial_risks = [rf for rf in risk_factors if rf.category == 'financial']
        assert len(financial_risks) > 0
        assert any('income' in rf.factor.lower() for rf in financial_risks)
    
    def test_disability_risk_assessment(self, analyzer, sample_student_input):
        """Test disability risk assessment"""
        sample_student_input.disability_status = 'Yes'
        sample_student_input.disability_details = 'Visual impairment'
        
        _, risk_factors, _ = analyzer._assess_dropout_risk(sample_student_input)
        
        # Should have health/disability risk factor
        health_risks = [rf for rf in risk_factors if rf.category == 'health']
        assert len(health_risks) > 0
    
    def test_recommend_interventions(self, analyzer):
        """Test intervention recommendations"""
        from backend.schemas import RiskFactor
        
        risk_factors = [
            RiskFactor(category='financial', factor='Low income', severity='high', score=20),
            RiskFactor(category='academic', factor='Poor grades', severity='medium', score=15)
        ]
        
        interventions = analyzer._recommend_interventions(risk_factors, 'high_school')
        
        assert len(interventions) > 0
        assert any('scholarship' in i.lower() for i in interventions)
        assert any('tutor' in i.lower() or 'coaching' in i.lower() for i in interventions)
    
    def test_generate_next_steps_high_risk(self, analyzer, sample_student_input):
        """Test next steps generation for high risk"""
        sample_student_input.family_income = 'Below Poverty Line'
        
        next_steps = analyzer._generate_next_steps('high_school', 'high', sample_student_input)
        
        assert len(next_steps) > 0
        # Should have urgent actions for high risk
        assert any('urgent' in step.lower() or '🚨' in step for step in next_steps)
    
    def test_full_analysis(self, analyzer, sample_student_input):
        """Test complete analysis pipeline"""
        result = analyzer.analyze(sample_student_input)
        
        # Check all required fields are present
        assert 'stage' in result
        assert 'dropout_risk' in result
        assert 'risk_score' in result
        assert 'risk_factors' in result
        assert 'interventions' in result
        assert 'next_steps' in result
        assert 'priority_areas' in result
        assert 'confidence_score' in result
        
        # Validate types
        assert isinstance(result['stage'], str)
        assert isinstance(result['dropout_risk'], str)
        assert isinstance(result['risk_score'], (int, float))
        assert isinstance(result['risk_factors'], list)
        assert isinstance(result['interventions'], list)
        assert isinstance(result['next_steps'], list)
        
        # Validate risk score range
        assert 0 <= result['risk_score'] <= 100
        
        # Validate confidence score range
        assert 0 <= result['confidence_score'] <= 1
