import unittest
import json
from unittest.mock import MagicMock, patch
from src.schemas import ComplaintAnalysis
from src.engine import (
    get_groq_client,
    get_async_groq_client,
    get_analysis_system_prompt
)

class TestEGovernancePipeline(unittest.TestCase):
    """
    Unit tests to verify structural components of E-Governance Portal Refactoring
    """

    def setUp(self):
        # Sample mock output from LLaMA in JSON Mode
        self.mock_json_response = {
            "department": "Water Supply & Sanitation",
            "sub_category": "Water Contamination",
            "severity_level": "CRITICAL",
            "priority_score": 9,
            "keywords": ["water", "contamination", "health emergency", "illness"],
            "needs_escalation": True,
            "sla_days": 1,
            "summary": "Entire colony has had contaminated water for 5 days, causing health concerns.",
            "overall_sentiment": "Very Negative",
            "frustration_level": 9,
            "emotional_indicators": ["suffering", "public health emergency"],
            "urgency_signals": ["5 days without water", "elderly are suffering"],
            "citizen_tone": "Distressed",
            "escalation_risk": "HIGH",
            "empathy_note": "Acknowledge the public health emergency and express deep empathy."
        }

    def test_pydantic_schema_validation(self):
        """
        Tests that Pydantic properly validates and parses the JSON response.
        """
        json_str = json.dumps(self.mock_json_response)
        
        # Validate parsing
        analysis = ComplaintAnalysis.model_validate_json(json_str)
        
        # Verify correct fields
        self.assertEqual(analysis.department, "Water Supply & Sanitation")
        self.assertEqual(analysis.severity_level, "CRITICAL")
        self.assertEqual(analysis.priority_score, 9)
        self.assertTrue(analysis.needs_escalation)
        self.assertEqual(analysis.sla_days, 1)
        self.assertEqual(analysis.overall_sentiment, "Very Negative")
        self.assertEqual(analysis.escalation_risk, "HIGH")

    def test_pydantic_schema_validation_failures(self):
        """
        Tests that invalid types or ranges fail schema validation.
        """
        # 1. Invalid Priority Score (out of range 1-10)
        invalid_score_data = self.mock_json_response.copy()
        invalid_score_data["priority_score"] = 12  # Must be <= 10
        with self.assertRaises(Exception):
            ComplaintAnalysis.model_validate_json(json.dumps(invalid_score_data))

        # 2. Invalid Severity Level (not in Literal)
        invalid_sev_data = self.mock_json_response.copy()
        invalid_sev_data["severity_level"] = "VERY_URGENT"  # Must be Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        with self.assertRaises(Exception):
            ComplaintAnalysis.model_validate_json(json.dumps(invalid_sev_data))

        # 3. Missing required key
        missing_key_data = self.mock_json_response.copy()
        del missing_key_data["department"]
        with self.assertRaises(Exception):
            ComplaintAnalysis.model_validate_json(json.dumps(missing_key_data))

    @patch.dict("os.environ", {}, clear=True)
    def test_missing_api_key_raises_value_error(self):
        """
        Tests that requesting a client without a set key raises ValueError.
        """
        with self.assertRaises(ValueError):
            get_groq_client()
        with self.assertRaises(ValueError):
            get_async_groq_client()

    def test_system_prompt_contains_specifications(self):
        """
        Verifies that the system prompt references critical categories and schemas.
        """
        prompt = get_analysis_system_prompt()
        self.assertIn("Public Works Department (PWD)", prompt)
        self.assertIn("Water Supply & Sanitation", prompt)
        self.assertIn("CRITICAL", prompt)
        self.assertIn("SLA Rules", prompt)

if __name__ == "__main__":
    unittest.main()
