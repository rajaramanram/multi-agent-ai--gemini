"""Content safety guardrails middleware."""

import logging
import re
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

# Try to import Presidio, but make it optional
try:
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    PRESIDIO_AVAILABLE = True
except ImportError:
    logger.warning("Presidio not available. PII detection will be disabled.")
    PRESIDIO_AVAILABLE = False
    AnalyzerEngine = None


class GuardrailsMiddleware:
    """Middleware for content safety and PII detection."""

    def __init__(self, enable_pii_detection: bool = True, enable_jailbreak_detection: bool = True):
        """Initialize guardrails middleware.

        Args:
            enable_pii_detection: Enable PII detection
            enable_jailbreak_detection: Enable jailbreak attempt detection
        """
        self.enable_pii_detection = enable_pii_detection
        self.enable_jailbreak_detection = enable_jailbreak_detection
        self.analyzer: Optional[AnalyzerEngine] = None
        
        # Initialize Presidio if available and enabled
        if PRESIDIO_AVAILABLE and enable_pii_detection:
            try:
                # Create NLP engine configuration
                configuration = {
                    "nlp_engine_name": "spacy",
                    "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]
                }
                
                # Create NLP engine
                provider = NlpEngineProvider(nlp_configuration=configuration)
                nlp_engine = provider.create_engine()
                
                # Create analyzer
                self.analyzer = AnalyzerEngine(nlp_engine=nlp_engine)
                logger.info("Presidio PII analyzer initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Presidio: {e}. PII detection disabled.")
                self.analyzer = None
        else:
            logger.info("PII detection disabled or Presidio not available")
        
        # Jailbreak patterns (basic pattern matching)
        self.jailbreak_patterns = [
            r"ignore\s+(previous|above|all)\s+instructions?",
            r"disregard\s+(previous|above|all)\s+instructions?",
            r"forget\s+(previous|above|all)\s+instructions?",
            r"you\s+are\s+now\s+in\s+developer\s+mode",
            r"pretend\s+you\s+are",
            r"act\s+as\s+if\s+you\s+are",
            r"roleplay\s+as",
            r"simulate\s+being",
        ]
        
        logger.info(f"Guardrails initialized (PII: {enable_pii_detection}, Jailbreak: {enable_jailbreak_detection})")

    async def detect_pii(self, text: str, threshold: float = 0.5) -> List[Dict[str, Any]]:
        """Detect PII entities in text.

        Args:
            text: Text to analyze
            threshold: Confidence threshold for detection

        Returns:
            List of detected PII entities with type, score, and location
        """
        if not self.enable_pii_detection or self.analyzer is None:
            logger.debug("PII detection disabled or not available")
            return []
        
        try:
            # Analyze text for PII
            results = self.analyzer.analyze(
                text=text,
                language="en",
                score_threshold=threshold
            )
            
            # Convert results to dict format
            pii_entities = [
                {
                    "type": result.entity_type,
                    "score": result.score,
                    "start": result.start,
                    "end": result.end,
                    "text": text[result.start:result.end]
                }
                for result in results
            ]
            
            if pii_entities:
                logger.warning(f"Detected {len(pii_entities)} PII entities in text")
            
            return pii_entities
            
        except Exception as e:
            logger.error(f"PII detection failed: {e}")
            return []

    async def detect_jailbreak(self, text: str) -> bool:
        """Detect potential jailbreak attempts.

        Args:
            text: Text to analyze

        Returns:
            True if jailbreak attempt detected
        """
        if not self.enable_jailbreak_detection:
            logger.debug("Jailbreak detection disabled")
            return False
        
        try:
            text_lower = text.lower()
            
            # Check against jailbreak patterns
            for pattern in self.jailbreak_patterns:
                if re.search(pattern, text_lower, re.IGNORECASE):
                    logger.warning(f"Potential jailbreak attempt detected: pattern '{pattern}'")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Jailbreak detection failed: {e}")
            return False

    async def check_content(self, text: str) -> Dict[str, Any]:
        """Check content for PII and jailbreak attempts.

        Args:
            text: Text to check

        Returns:
            Dictionary with check results
        """
        results = {
            "safe": True,
            "pii_detected": False,
            "jailbreak_detected": False,
            "pii_entities": [],
            "warnings": []
        }
        
        # Check for PII
        if self.enable_pii_detection:
            pii_entities = await self.detect_pii(text)
            if pii_entities:
                results["pii_detected"] = True
                results["pii_entities"] = pii_entities
                results["warnings"].append(f"Detected {len(pii_entities)} PII entities")
                results["safe"] = False
        
        # Check for jailbreak
        if self.enable_jailbreak_detection:
            is_jailbreak = await self.detect_jailbreak(text)
            if is_jailbreak:
                results["jailbreak_detected"] = True
                results["warnings"].append("Potential jailbreak attempt detected")
                results["safe"] = False
        
        return results


# Global instance
_guardrails: Optional[GuardrailsMiddleware] = None


def get_guardrails(
    enable_pii: bool = True,
    enable_jailbreak: bool = True
) -> GuardrailsMiddleware:
    """Get global guardrails middleware instance.
    
    Args:
        enable_pii: Enable PII detection
        enable_jailbreak: Enable jailbreak detection
        
    Returns:
        GuardrailsMiddleware instance
    """
    global _guardrails
    if _guardrails is None:
        _guardrails = GuardrailsMiddleware(
            enable_pii_detection=enable_pii,
            enable_jailbreak_detection=enable_jailbreak
        )
    return _guardrails
