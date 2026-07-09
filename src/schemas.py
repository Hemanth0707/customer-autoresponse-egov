from pydantic import BaseModel, Field
from typing import List, Literal

class ComplaintAnalysis(BaseModel):
    """
    Unified schema representing both the classification and sentiment analysis of a citizen's complaint.
    """
    # Classification Parameters
    department: str = Field(
        ..., 
        description="The government department responsible for resolving the complaint (e.g., Public Works Department (PWD), Water Supply & Sanitation, Electricity & Power Board, Municipal Corporation, Health & Medical Services, Revenue & Land Records, Police & Law Enforcement, Transport & Road Safety, Education Department, Social Welfare Department, Environment & Pollution Control, Food & Civil Supplies, Other / General Administration)"
    )
    sub_category: str = Field(
        ..., 
        description="The specific type of issue within the department (e.g., Road Pothole, Water Contamination, Bill Discrepancy, Garbage Accumulation)"
    )
    severity_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(
        ..., 
        description="The severity level of the complaint based on urgency and public health/safety impact"
    )
    priority_score: int = Field(
        ..., 
        description="A score from 1 to 10 indicating how urgently the complaint must be addressed (10 is most urgent)", 
        ge=1, 
        le=10
    )
    keywords: List[str] = Field(
        ..., 
        description="List of key terms extracted from the complaint text that led to this classification"
    )
    needs_escalation: bool = Field(
        ..., 
        description="Whether the complaint requires prompt escalation to higher authorities"
    )
    sla_days: int = Field(
        ..., 
        description="Recommended resolution timeline in days (usually: CRITICAL=1, HIGH=7, MEDIUM=15, LOW=30)"
    )
    summary: str = Field(
        ..., 
        description="A concise, one-sentence summary of the main issue described in the complaint"
    )

    # Sentiment Analysis Parameters
    overall_sentiment: Literal["Positive", "Neutral", "Negative", "Very Negative"] = Field(
        ..., 
        description="The overall emotional tone expressed by the citizen"
    )
    frustration_level: int = Field(
        ..., 
        description="A score from 1 to 10 representing how frustrated or distressed the citizen is (10 is extremely frustrated)", 
        ge=1, 
        le=10
    )
    emotional_indicators: List[str] = Field(
        ..., 
        description="Key emotional phrases or indicators of distress detected in the complaint text"
    )
    urgency_signals: List[str] = Field(
        ..., 
        description="Words or phrases indicating immediate urgency or distress (e.g., 'immediately', 'health emergency', 'suffering')"
    )
    citizen_tone: str = Field(
        ..., 
        description="The tone of the citizen (e.g., Distressed, Aggressive, Polite, Formal, Informal)"
    )
    escalation_risk: Literal["LOW", "MEDIUM", "HIGH"] = Field(
        ..., 
        description="Risk score representing the likelihood of the citizen escalating the complaint to courts, media, or higher officials"
    )
    empathy_note: str = Field(
        ..., 
        description="A brief instruction or tip on how the acknowledgement letter should be written to address the citizen's specific emotions"
    )
