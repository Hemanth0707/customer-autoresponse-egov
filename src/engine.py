import os
import json
import datetime
import asyncio
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from groq import Groq, AsyncGroq

# Attempt to load schema with flexible paths to support running as module or direct script
try:
    from src.schemas import ComplaintAnalysis
except ImportError:
    from schemas import ComplaintAnalysis

# Load environment variables
load_dotenv()

def get_groq_client(api_key: Optional[str] = None) -> Groq:
    """
    Initializes and returns a synchronous Groq client.
    """
    key = api_key or os.getenv("GROQ_API_KEY")
    if not key:
        raise ValueError(
            "Groq API Key not found. Please set the GROQ_API_KEY environment variable "
            "or pass it directly."
        )
    return Groq(api_key=key)

def get_async_groq_client(api_key: Optional[str] = None) -> AsyncGroq:
    """
    Initializes and returns an asynchronous Groq client.
    """
    key = api_key or os.getenv("GROQ_API_KEY")
    if not key:
        raise ValueError(
            "Groq API Key not found. Please set the GROQ_API_KEY environment variable "
            "or pass it directly."
        )
    return AsyncGroq(api_key=key)

def get_analysis_system_prompt() -> str:
    """
    Returns the system prompt instructing the LLM on classification categories,
    severity rules, and the required Pydantic JSON structure.
    """
    return """You are an advanced AI classification and sentiment analysis system for a government e-governance portal.
Your task is to analyze citizen complaints and return a structured JSON response.

Available Departments:
- Public Works Department (PWD): Issues related to roads, bridges, streetlights, public buildings, infrastructure.
- Water Supply & Sanitation: Issues related to drinking water, water shortage, leakages, sewage, drainage.
- Electricity & Power Board: Power outages, voltage fluctuations, billing discrepancies, meter issues, sparking wires.
- Municipal Corporation: Sanitation, garbage collection, stray animal control, parks, illegal street vendors.
- Health & Medical Services: Government hospitals, disease outbreaks, lack of medicines, clinics, hygiene.
- Revenue & Land Records: Property registration, land disputes, taxation, mutation, certificates (caste, birth, etc.).
- Police & Law Enforcement: Security, thefts, traffic issues, harassment, lack of patrolling, public safety.
- Transport & Road Safety: Public buses, traffic signals, road signs, driving licenses, vehicle pollution.
- Education Department: Government schools, teacher absence, mid-day meals, school infrastructure, admissions.
- Social Welfare Department: Pensions, disability support, ration cards, subsidies, welfare schemes.
- Environment & Pollution Control: Air pollution, industrial waste, noise pollution, burning of plastic.
- Food & Civil Supplies: PDS shops, black marketing, artificial inflation, adulteration.
- Other / General Administration: Issues that do not fit the above or general governance inquiries.

Severity Levels & SLA Rules:
- LOW: Minor inconveniences, routine issues. (SLA: 30 days, SLA Days = 30)
- MEDIUM: Moderate inconvenience, needs action soon. (SLA: 15 days, SLA Days = 15)
- HIGH: Serious issue affecting daily life or local community. (SLA: 7 days, SLA Days = 7)
- CRITICAL: Emergency, life-threatening, public health threat, or severe hazard. (SLA: 1 day, SLA Days = 1)

Return a single JSON object. Ensure all fields in the JSON map exactly to these specifications:
- department: string (Must select from the list of available departments above)
- sub_category: string (Specific sub-issue, e.g. "Road Pothole", "Garbage Collection Failure", "Inflated Power Bill")
- severity_level: string (One of: "LOW", "MEDIUM", "HIGH", "CRITICAL")
- priority_score: integer (Between 1 and 10, where 10 is the most urgent)
- keywords: array of strings (Core keywords indicating the problem)
- needs_escalation: boolean (true if severity is HIGH or CRITICAL, or if there is severe risk/public impact)
- sla_days: integer (The SLA days number: 1, 7, 15, or 30 depending on severity_level)
- summary: string (A concise, one-sentence summary of the complaint)
- overall_sentiment: string (One of: "Positive", "Neutral", "Negative", "Very Negative")
- frustration_level: integer (Between 1 and 10, indicating citizen's distress level)
- emotional_indicators: array of strings (Phrases containing emotional markers, e.g. "disgusted", "suffering", "completely unacceptable")
- urgency_signals: array of strings (Phrases signaling time urgency, e.g. "5 days without water", "elderly are suffering", "immediate action")
- citizen_tone: string (e.g. "Distressed", "Aggressive", "Polite", "Formal", "Frustrated")
- escalation_risk: string (One of: "LOW", "MEDIUM", "HIGH" based on likelihood of media/legal action)
- empathy_note: string (Instructions on how to write the response letter to match the citizen's emotional state, e.g. "Acknowledge the public health emergency and express deep empathy for the children and elderly residents.")

Important: Return ONLY a valid JSON object. Do not include markdown formatting like ```json or any introductory/concluding text.
"""

def analyze_complaint(
    complaint_text: str,
    citizen_name: str = "Citizen",
    complaint_id: Optional[str] = None,
    api_key: Optional[str] = None,
    model: str = "llama-3.1-8b-instant"
) -> ComplaintAnalysis:
    """
    Performs classification and sentiment analysis on a complaint in a single API call.
    Parses output safely into the ComplaintAnalysis Pydantic model.
    """
    client = get_groq_client(api_key)
    ref_id = complaint_id or "N/A"
    
    user_prompt = f"""Analyze the following citizen complaint:
Reference ID: {ref_id}
Citizen Name: {citizen_name}

Complaint Text:
\"\"\"
{complaint_text}
\"\"\"
"""
    
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": get_analysis_system_prompt()},
            {"role": "user", "content": user_prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.1  # Lower temperature for consistent structured JSON output
    )
    
    response_content = response.choices[0].message.content
    
    # Clean up the output if LLaMA accidentally wraps it in markdown backticks
    response_content = response_content.strip()
    if response_content.startswith("```json"):
        response_content = response_content[7:]
    if response_content.endswith("```"):
        response_content = response_content[:-3]
    response_content = response_content.strip()

    # Parse and validate the response against the Pydantic schema
    return ComplaintAnalysis.model_validate_json(response_content)

def generate_auto_response(
    complaint_text: str,
    citizen_name: str,
    analysis: ComplaintAnalysis,
    complaint_id: Optional[str] = None,
    api_key: Optional[str] = None,
    model: str = "llama-3.1-8b-instant"
) -> str:
    """
    Generates a formal, empathetic government acknowledgement letter based on the
    validated analysis details and original complaint.
    """
    client = get_groq_client(api_key)
    today = datetime.date.today().strftime("%d %B %Y")
    ref_id = complaint_id or f"EGP-{datetime.datetime.now().strftime('%Y%m%d%H%M')}"
    
    system_prompt = """You are the official auto-response generation system for the National E-Governance Portal.
Your job is to write a formal, professional, and highly empathetic acknowledgement letter from a government department to a citizen.
The letter must read as a high-quality official response. It must acknowledge the specific details of the complaint, the department assigned, and the expected resolution timeline.
Apply the specific empathy guidelines provided in the analysis parameters to tailor the emotional tone of the letter.
"""
    
    user_prompt = f"""Generate a formal government response letter based on the following details:

Date of Receipt     : {today}
Reference ID        : {ref_id}
Citizen Name        : {citizen_name}
Original Complaint  :
\"\"\"
{complaint_text}
\"\"\"

Analysis Details:
- Assigned Department : {analysis.department}
- Sub-category        : {analysis.sub_category}
- Severity Level      : {analysis.severity_level} (SLA: {analysis.sla_days} days)
- Priority Score      : {analysis.priority_score}/10
- Main Summary        : {analysis.summary}
- Citizen Tone        : {analysis.citizen_tone}
- Empathy Guidelines  : {analysis.empathy_note}

Letter Requirements:
1. Official Header: Letterhead style with 'NATIONAL E-GOVERNANCE PORTAL', date, and reference ID.
2. Salutation: "Dear {citizen_name},"
3. Acknowledging details: Address their concern directly, showing that the system has processed the text and understood the summary.
4. Action Taken: Clearly state that the complaint has been classified under the '{analysis.department}' and forwarded to the relevant officers for {analysis.sub_category}.
5. Expected Timeline: Inform them of the official SLA resolution timeline:
   - CRITICAL -> Within 24 hours (1 day)
   - HIGH -> Within 7 days
   - MEDIUM -> Within 15 days
   - LOW -> Within 30 days
   Use the value: {analysis.sla_days} days.
6. Tracking & Support: Explain how they can track progress (using the Reference ID: {ref_id} on the portal).
7. Contact for Escalation: Mention a general escalation channel if the issue is not resolved within the SLA.
8. Sign-off: Use a formal official closing, e.g., "Sincerely, Office of the Grievance Commissioner, National E-Governance Portal."
9. Tone: Empathetic, reassuring, and professional. Match the empathy guidelines: '{analysis.empathy_note}'.
"""
    
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.3
    )
    
    return response.choices[0].message.content

async def analyze_single_complaint_async(
    client: AsyncGroq,
    complaint_text: str,
    citizen_name: str,
    complaint_id: Optional[str] = None,
    model: str = "llama-3.1-8b-instant"
) -> Dict[str, Any]:
    """
    Asynchronous helper to analyze a single complaint.
    Returns a dict with either the parsed ComplaintAnalysis model or error details.
    """
    ref_id = complaint_id or "N/A"
    user_prompt = f"""Analyze the following citizen complaint:
Reference ID: {ref_id}
Citizen Name: {citizen_name}

Complaint Text:
\"\"\"
{complaint_text}
\"\"\"
"""
    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": get_analysis_system_prompt()},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.1
        )
        
        response_content = response.choices[0].message.content.strip()
        
        # Clean markdown wraps if present
        if response_content.startswith("```json"):
            response_content = response_content[7:]
        if response_content.endswith("```"):
            response_content = response_content[:-3]
        response_content = response_content.strip()
        
        analysis = ComplaintAnalysis.model_validate_json(response_content)
        return {
            "success": True,
            "complaint_id": complaint_id,
            "citizen_name": citizen_name,
            "complaint_text": complaint_text,
            "analysis": analysis,
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "complaint_id": complaint_id,
            "citizen_name": citizen_name,
            "complaint_text": complaint_text,
            "analysis": None,
            "error": str(e)
        }

async def batch_analyze_async(
    complaints: List[Dict[str, Any]],
    api_key: Optional[str] = None,
    model: str = "llama-3.1-8b-instant"
) -> List[Dict[str, Any]]:
    """
    Processes a list of complaints concurrently using AsyncGroq client and asyncio.gather.
    Each item in the complaints list should be a dictionary with keys:
    - 'complaint_text' (str)
    - 'citizen_name' (str, optional, defaults to 'Citizen')
    - 'complaint_id' (str, optional)
    """
    client = get_async_groq_client(api_key)
    
    tasks = []
    for item in complaints:
        text = item.get("complaint_text", "")
        name = item.get("citizen_name", "Citizen")
        cid = item.get("complaint_id")
        
        tasks.append(
            analyze_single_complaint_async(
                client=client,
                complaint_text=text,
                citizen_name=name,
                complaint_id=cid,
                model=model
            )
        )
        
    results = await asyncio.gather(*tasks)
    return results
