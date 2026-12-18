from datetime import datetime, date
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database.session import Base


class TimestampMixin:
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


# 1. Users
class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False)  # 'placement_team' or 'student'
    is_active = Column(Boolean, default=True, nullable=False)

    student = relationship("Student", back_populates="user", uselist=False, cascade="all, delete-orphan")
    placement_member = relationship(
        "CollegePlacementMember", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


# 2. Students
class Student(Base, TimestampMixin):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    student_code = Column(String(64), unique=True, nullable=False, index=True)
    register_number = Column(String(64), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False, index=True)
    department = Column(String(120), nullable=False, index=True)
    year_of_study = Column(Integer, nullable=False)
    email = Column(String(255), unique=True, nullable=False)

    user = relationship("User", back_populates="student")
    profile = relationship("StudentProfile", back_populates="student", uselist=False, cascade="all, delete-orphan")
    skill_profiles = relationship("StudentSkillProfile", back_populates="student", cascade="all, delete-orphan")
    assessment_results = relationship("AssessmentResult", back_populates="student", cascade="all, delete-orphan")
    skill_gap_analyses = relationship("SkillGapAnalysis", back_populates="student", cascade="all, delete-orphan")
    feedback_records = relationship("DailyPersonalizedFeedback", back_populates="student", cascade="all, delete-orphan")
    historical_progress = relationship("HistoricalProgress", back_populates="student", cascade="all, delete-orphan")
    model_predictions = relationship("ModelPrediction", back_populates="student", cascade="all, delete-orphan")


# 3. College placement team members
class CollegePlacementMember(Base, TimestampMixin):
    __tablename__ = "college_placement_members"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    designation = Column(String(120), nullable=False, default="Placement Coordinator")
    department = Column(String(120), nullable=False, default="Training & Placement Cell")
    email = Column(String(255), unique=True, nullable=False)

    user = relationship("User", back_populates="placement_member")


# 4. Student profiles
class StudentProfile(Base, TimestampMixin):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), unique=True, nullable=False)
    cgpa = Column(Float, nullable=False, default=0.0)
    technical_skills = Column(JSON, nullable=False, default=list)
    programming_languages = Column(JSON, nullable=False, default=list)
    projects = Column(JSON, nullable=False, default=list)
    internships = Column(JSON, nullable=False, default=list)
    certifications = Column(JSON, nullable=False, default=list)
    aptitude_score = Column(Float, nullable=False, default=50.0)  # 0-100 scale
    communication_score = Column(Float, nullable=False, default=50.0)  # 0-100 scale
    # Preserved original dataset attributes (kept strictly separate from daily assessments)
    is_demo_dataset_record = Column(Boolean, default=False, nullable=False)
    age = Column(Integer, nullable=True)
    gender = Column(String(32), nullable=True)
    college_tier = Column(String(64), nullable=True)
    original_placement_outcome = Column(String(64), nullable=True)
    original_salary = Column(Float, nullable=True)
    original_dataset_attributes = Column(JSON, nullable=False, default=dict)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    student = relationship("Student", back_populates="profile")


# 10. Companies (defined before Assessments for FK reference)
class Company(Base, TimestampMixin):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    role_title = Column(String(255), nullable=False, default="Software Engineer")
    industry = Column(String(120), nullable=False, default="IT & Software")
    description = Column(Text, nullable=True)
    expectations = Column(Text, nullable=True)
    other_requirements = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    requirements = relationship("CompanyRequirement", back_populates="company", cascade="all, delete-orphan")


# 11. Company requirements
class CompanyRequirement(Base, TimestampMixin):
    __tablename__ = "company_requirements"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False)
    category = Column(String(64), nullable=False, default="technical")  # technical, programming, aptitude, communication
    required_level = Column(Float, nullable=False)  # 0-100 scale
    weight = Column(Float, nullable=False, default=1.0)

    company = relationship("Company", back_populates="requirements")

    __table_args__ = (
        UniqueConstraint("company_id", "skill_name", name="uq_company_skill"),
    )


# 5. Assessments
class Assessment(Base, TimestampMixin):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    assessment_date = Column(Date, nullable=False, default=date.today, index=True)
    total_marks = Column(Float, nullable=False)
    description = Column(Text, nullable=True)
    external_platform = Column(String(120), nullable=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="SET NULL"), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    topics = relationship("AssessmentTopic", back_populates="assessment", cascade="all, delete-orphan")
    uploaded_reports = relationship("UploadedReport", back_populates="assessment", cascade="all, delete-orphan")
    results = relationship("AssessmentResult", back_populates="assessment", cascade="all, delete-orphan")
    company = relationship("Company")


# 6. Assessment topics
class AssessmentTopic(Base, TimestampMixin):
    __tablename__ = "assessment_topics"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_name = Column(String(120), nullable=False)
    mapped_skill = Column(String(120), nullable=False)
    max_marks = Column(Float, nullable=True)

    assessment = relationship("Assessment", back_populates="topics")


# 7. Uploaded reports
class UploadedReport(Base, TimestampMixin):
    __tablename__ = "uploaded_reports"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="SET NULL"), nullable=True)
    original_filename = Column(String(255), nullable=False)
    stored_path = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)
    total_rows = Column(Integer, nullable=False, default=0)
    valid_rows = Column(Integer, nullable=False, default=0)
    status = Column(String(50), nullable=False, default="confirmed")
    requirement_snapshot = Column(JSON, nullable=False, default=dict)
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    assessment = relationship("Assessment", back_populates="uploaded_reports")
    results = relationship("AssessmentResult", back_populates="uploaded_report")


# 8. Assessment results
class AssessmentResult(Base, TimestampMixin):
    __tablename__ = "assessment_results"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_report_id = Column(Integer, ForeignKey("uploaded_reports.id", ondelete="SET NULL"), nullable=True)
    assessment_date = Column(Date, nullable=False, index=True)
    obtained_marks = Column(Float, nullable=False)
    max_marks = Column(Float, nullable=False)
    percentage = Column(Float, nullable=False)
    has_topic_breakdown = Column(Boolean, default=False, nullable=False)
    is_corrected = Column(Boolean, default=False, nullable=False)
    correction_note = Column(Text, nullable=True)

    student = relationship("Student", back_populates="assessment_results")
    assessment = relationship("Assessment", back_populates="results")
    uploaded_report = relationship("UploadedReport", back_populates="results")
    topic_marks = relationship("TopicWiseMark", back_populates="assessment_result", cascade="all, delete-orphan")
    feedbacks = relationship("DailyPersonalizedFeedback", back_populates="assessment_result", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("student_id", "assessment_id", name="uq_student_assessment_result"),
    )


# 9. Topic-wise marks
class TopicWiseMark(Base, TimestampMixin):
    __tablename__ = "topic_wise_marks"

    id = Column(Integer, primary_key=True, index=True)
    assessment_result_id = Column(
        Integer, ForeignKey("assessment_results.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessment_topic_id = Column(
        Integer, ForeignKey("assessment_topics.id", ondelete="SET NULL"), nullable=True
    )
    topic_name = Column(String(120), nullable=False)
    mapped_skill = Column(String(120), nullable=False)
    obtained_marks = Column(Float, nullable=False)
    max_marks = Column(Float, nullable=False)
    percentage = Column(Float, nullable=False)

    assessment_result = relationship("AssessmentResult", back_populates="topic_marks")


# 12. Student skill profiles
class StudentSkillProfile(Base, TimestampMixin):
    __tablename__ = "student_skill_profiles"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False, index=True)
    category = Column(String(64), nullable=False, default="technical")
    current_level = Column(Float, nullable=False, default=50.0)  # 0-100 scale
    source = Column(String(64), nullable=False, default="profile")

    student = relationship("Student", back_populates="skill_profiles")

    __table_args__ = (
        UniqueConstraint("student_id", "skill_name", name="uq_student_skill"),
    )


# 13. Skill gap analysis
class SkillGapAnalysis(Base, TimestampMixin):
    __tablename__ = "skill_gap_analyses"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="SET NULL"), nullable=True)
    assessment_result_id = Column(
        Integer, ForeignKey("assessment_results.id", ondelete="SET NULL"), nullable=True
    )
    cosine_similarity = Column(Float, nullable=False, default=0.0)
    gaps_json = Column(JSON, nullable=False, default=list)
    skills_to_improve = Column(JSON, nullable=False, default=list)
    skills_meeting_req = Column(JSON, nullable=False, default=list)

    student = relationship("Student", back_populates="skill_gap_analyses")
    company = relationship("Company")


# 14. Daily personalized feedback
class DailyPersonalizedFeedback(Base, TimestampMixin):
    __tablename__ = "daily_personalized_feedback"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_result_id = Column(
        Integer, ForeignKey("assessment_results.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="SET NULL"), nullable=True)
    line_1 = Column(Text, nullable=False)
    line_2 = Column(Text, nullable=False)
    full_feedback = Column(Text, nullable=False)
    recommendations_json = Column(JSON, nullable=False, default=list)
    generation_method = Column(String(64), nullable=False, default="recommendation_agent_template")
    version = Column(Integer, nullable=False, default=1)
    is_active = Column(Boolean, default=True, nullable=False)
    audit_note = Column(Text, nullable=True)

    student = relationship("Student", back_populates="feedback_records")
    assessment_result = relationship("AssessmentResult", back_populates="feedbacks")


# 15. Historical progress
class HistoricalProgress(Base, TimestampMixin):
    __tablename__ = "historical_progress"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_result_id = Column(
        Integer, ForeignKey("assessment_results.id", ondelete="CASCADE"), nullable=False, index=True
    )
    record_date = Column(Date, nullable=False, index=True)
    marks_obtained = Column(Float, nullable=False)
    max_marks = Column(Float, nullable=False)
    percentage = Column(Float, nullable=False)
    previous_percentage = Column(Float, nullable=True)
    delta_percentage = Column(Float, nullable=True)
    trend = Column(String(32), nullable=False, default="initial")  # improved, declined, unchanged, initial
    skill_snapshot = Column(JSON, nullable=False, default=dict)

    student = relationship("Student", back_populates="historical_progress")


# 16. Model predictions
class ModelPrediction(Base, TimestampMixin):
    __tablename__ = "model_predictions"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_result_id = Column(
        Integer, ForeignKey("assessment_results.id", ondelete="SET NULL"), nullable=True
    )
    model_name = Column(String(120), nullable=False)
    predicted_label = Column(String(32), nullable=False)  # Internal research use only: Low, Medium, High
    probabilities_json = Column(JSON, nullable=False, default=dict)
    tree_votes_json = Column(JSON, nullable=False, default=dict)
    feature_vector_json = Column(JSON, nullable=False, default=dict)
    is_synthetic_context = Column(Boolean, default=False, nullable=False)

    student = relationship("Student", back_populates="model_predictions")
    explanation = relationship(
        "ShapLimeExplanation", back_populates="prediction", uselist=False, cascade="all, delete-orphan"
    )


# 17. SHAP/LIME explanations
class ShapLimeExplanation(Base, TimestampMixin):
    __tablename__ = "shap_lime_explanations"

    id = Column(Integer, primary_key=True, index=True)
    model_prediction_id = Column(
        Integer, ForeignKey("model_predictions.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    shap_values_json = Column(JSON, nullable=False, default=list)
    lime_weights_json = Column(JSON, nullable=False, default=list)
    top_positive_factors = Column(JSON, nullable=False, default=list)
    top_negative_factors = Column(JSON, nullable=False, default=list)
    base_value = Column(Float, nullable=True)

    prediction = relationship("ModelPrediction", back_populates="explanation")


# 18. Agent execution logs
class AgentExecutionLog(Base, TimestampMixin):
    __tablename__ = "agent_execution_logs"

    id = Column(Integer, primary_key=True, index=True)
    trace_id = Column(String(64), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="SET NULL"), nullable=True, index=True)
    assessment_result_id = Column(
        Integer, ForeignKey("assessment_results.id", ondelete="SET NULL"), nullable=True
    )
    agent_name = Column(String(80), nullable=False)
    step_order = Column(Integer, nullable=False, default=1)
    status = Column(String(32), nullable=False)  # started, completed, failed
    input_summary = Column(JSON, nullable=False, default=dict)
    output_summary = Column(JSON, nullable=False, default=dict)
    error_message = Column(Text, nullable=True)
    duration_ms = Column(Float, nullable=True)
