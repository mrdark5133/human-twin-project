import os
from abc import ABC, abstractmethod
import httpx
import logging

logger = logging.getLogger(__name__)

class AIProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, system_instruction: str = None) -> str:
        pass

class GeminiProvider(AIProvider):
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        # Default model is gemini-2.5-flash as it is fast and supports system instructions
        self.model = os.getenv("AI_MODEL", "gemini-2.5-flash")
        
    def generate(self, prompt: str, system_instruction: str = None) -> str:
        if not self.api_key:
            logger.warning("GEMINI_API_KEY is not configured.")
            return "[ERROR: GEMINI_API_KEY is missing from environment. Please run the powershell credential command or add it to your .env file to enable the Digital Twin AI assistant.]"
            
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ]
        }
        
        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [
                    {"text": system_instruction}
                ]
            }
            
        try:
            response = httpx.post(url, json=payload, timeout=30.0)
            if response.status_code != 200:
                logger.error(f"Gemini API returned error code {response.status_code}: {response.text}")
                return f"[ERROR: Gemini API call failed with status code {response.status_code}: {response.text}]"
                
            result = response.json()
            # Extract content text
            candidates = result.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts:
                    return parts[0].get("text", "")
                    
            return "[ERROR: Gemini API response did not contain candidates or content parts]"
            
        except Exception as e:
            logger.error(f"Exception during Gemini API call: {str(e)}")
            return f"[ERROR: Failed to communicate with Gemini API: {str(e)}]"

# Provider Factory
def get_ai_provider() -> AIProvider:
    provider_type = os.getenv("AI_PROVIDER", "gemini").lower()
    if provider_type == "gemini":
        return GeminiProvider()
    else:
        # Fallback/default placeholder
        return GeminiProvider()
