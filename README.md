# 🏛️ Intelligent E-Governance Grievance Center

[![Python Version](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit App](https://img.shields.io/badge/Streamlit-App-FF4B4B?style=flat&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Llama-3.1-8B](https://img.shields.io/badge/LLM-Llama--3.1--8B-046A38?style=flat)](https://groq.com/)
[![Pydantic v2](https://img.shields.io/badge/Validation-Pydantic%20v2-e92063?style=flat&logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)

An enterprise-grade, production-ready AI software engineering project that automates ticket ingestion, department routing, severity classification, citizen sentiment profiling, and official response drafting. Built using **Groq (LLaMA 3.1)**, **Pydantic v2**, and **Streamlit**.

This architecture is optimized for low latency, high throughput, and strict schema validation—making it an ideal blueprint for modern LLM-in-production pipelines.

---

## 🛠️ System Architecture

The pipeline is split into a modular decoupled system to separate schemas, LLM execution logic, and UI display layers:

```text
[Citizen Input] -> [Streamlit Web UI (Single / Batch Ingest)]
                           |
                           v
              [src/engine.py: Orchestrator]
                           |
       +-------------------+-------------------+
       | (JSON Mode API Call)                  | (Chained Context)
       v                                       v
[Groq API: LLaMA 3.1]                 [Groq API: LLaMA 3.1]
(Unified Analysis Prompt)             (Response Draft Prompt)
       |                                       |
       v (ComplaintAnalysis Model)             v
[src/schemas.py]                      [Formatted Acknowledgement Letter]
(Strict Pydantic Validation)                   |
       |                                       v
       +----------------------------> [Streamlit UI Dashboard]
                                      (Visual Cards, Badges, Exports)
```

---

## 🚀 Key Technical Features

### 1. Unified Single-Prompt Chain (Cost & Token Savings)
Instead of invoking separate LLM requests for categorization, severity scoring, and sentiment parsing, the pipeline merges these jobs into a **single structured analysis prompt**. This consolidation:
* **Saves ~50% in LLM API token costs.**
* **Reduces network round-trip latency** by combining inference steps.

### 2. Structured JSON Outputs with Pydantic v2
We transitioned away from fragile regular expressions or string splits (`.split("\n")`) which crash when the LLM outputs arbitrary text. 
* Utilizes Groq's **JSON Mode** (`response_format={"type": "json_object"}`).
* Enforces validation at the system boundary using **Pydantic's `BaseModel`**. If the model output deviates from required domains or data ranges, it is caught immediately with detailed schema alerts rather than causing silent application failure.

### 3. Concurrent Batch Ingestion (Async Pipelines)
To scale ingestion for high-traffic municipal portals, sequential loops are rewritten to run asynchronously using **Python `asyncio`** and **`AsyncGroq`**.
* Multiple citizen complaints are dispatched concurrently.
* Network wait times are overlapped, boosting bulk processing speeds.

### 4. Real-Time Latency & Throughput Profiling
The batch ingestion portal logs profiling analytics to demonstrate production scalability:
* **Total Elapsed Time** (seconds)
* **Average Latency per Ticket** (seconds/req)
* **System Throughput** (Requests/second)

---

## 📂 Project Structure

```text
├── .env.example              # Environment variables template
├── requirements.txt          # Python dependencies
├── verify_pipeline.py        # Local programmatic unit test suite
├── src/
│   ├── __init__.py           # Package marker
│   ├── schemas.py            # Pydantic validation schemas
│   ├── engine.py             # LLM orchestration and client APIs
│   └── app.py                # Streamlit enterprise dashboard
```

---

## 📊 Before vs. After (Pipeline Data Flow)

### 1. Ingested Input (Raw Citizen Grievance)
> **Name:** Priya Sharma | **ID:** EGP-2024-002
>
> *"Our entire colony (approximately 200 households) has not received water supply for the past 5 days. The situation is critical as elderly residents and children are suffering. People are forced to buy water at exorbitant prices. Some residents have developed waterborne illness symptoms. This is a public health emergency that needs immediate resolution."*

### 2. Parsed JSON Metrics (Validated via `ComplaintAnalysis`)
The raw text is mapped into this structured JSON object in a single pass:

| Field | Parsed Value | Validation Constraint / Type |
| :--- | :--- | :--- |
| **`department`** | `Water Supply & Sanitation` | `str` (Department Category) |
| **`severity_level`** | `CRITICAL` | `Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]` |
| **`priority_score`** | `10` | `int` (range: 1 - 10) |
| **`needs_escalation`**| `True` | `bool` |
| **`sla_days`** | `1` | `int` (Resolution SLA timeline) |
| **`overall_sentiment`**| `Very Negative` | `Literal["Positive", "Neutral", "Negative", "Very Negative"]` |
| **`frustration_level`**| `10` | `int` (range: 1 - 10) |
| **`escalation_risk`** | `HIGH` | `Literal["LOW", "MEDIUM", "HIGH"]` |
| **`empathy_note`** | `Acknowledge the public health emergency and express deep empathy for children and elderly.` | `str` (Custom LLM response guideline) |

### 3. Generated Response Letter Preview
Based on the validated schema context, a formal, highly empathetic acknowledgment letter is generated:

```text
============================================================
NATIONAL E-GOVERNANCE PORTAL | OFFICE OF GRIEVANCE REDRESSAL
============================================================
Date: 09 July 2026
Reference ID: EGP-2024-002

Dear Priya Sharma,

Thank you for contacting the National E-Governance Portal. We have received your urgent concern 
regarding the water supply interruption and contamination reported in your colony. 

Given the public health risks and the distress caused to children and elderly residents, your 
grievance has been classified as CRITICAL and escalated to the Water Supply & Sanitation Department 
for immediate action.

An investigation has been initiated. Under our priority SLA guidelines, this issue will be 
addressed within 24 hours. You can track progress on the portal using Reference ID: EGP-2024-002.

Sincerely,
Office of the Grievance Commissioner
National E-Governance Portal
```

---

## ⚡ Quick Start & Installation

### 1. Clone & Set Up Directory
Navigate to your repository and initialize the virtual environment:
```powershell
# Create environment
python -m venv venv

# Activate environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Windows (CMD):
.\venv\Scripts\activate.bat
# On macOS/Linux:
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure API Keys
Copy `.env.example` to `.env` and fill in your `GROQ_API_KEY`:
```bash
# On Windows (PowerShell):
Copy-Item .env.example .env
# On Windows (CMD):
copy .env.example .env
```
Open `.env` and edit:
```env
GROQ_API_KEY=gsk_your_groq_api_key_here
```

### 4. Run Verification Suite
Run the local unit tests to verify the schema validation logic:
```bash
python verify_pipeline.py
```

### 5. Launch local application
```bash
streamlit run src/app.py
```
Streamlit will launch and open the dashboard automatically in your browser at `http://localhost:8501`.
