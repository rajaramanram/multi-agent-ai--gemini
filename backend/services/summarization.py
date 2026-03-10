"""Text summarization service.

Provides various text summarization capabilities
using LLM for high-quality summaries.
"""

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

from config.llm import LLMManager, get_llm_manager

logger = logging.getLogger(__name__)


class SummaryStyle(str, Enum):
    """Summary style options."""
    CONCISE = "concise"       # Brief, key points only
    DETAILED = "detailed"     # Comprehensive summary
    BULLET = "bullet"         # Bullet point format
    EXECUTIVE = "executive"   # Executive summary style
    TECHNICAL = "technical"   # Technical summary


@dataclass
class SummaryResult:
    """Summary result with metadata."""
    summary: str
    original_length: int
    summary_length: int
    compression_ratio: float
    style: SummaryStyle
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "summary": self.summary,
            "original_length": self.original_length,
            "summary_length": self.summary_length,
            "compression_ratio": self.compression_ratio,
            "style": self.style.value
        }


class SummarizationService:
    """Service for text summarization.
    
    Features:
    - Multiple summary styles
    - LLM-based summarization
    - Batch processing
    - Length control
    """

    _instance: Optional["SummarizationService"] = None

    def __init__(
        self,
        llm_manager: Optional[LLMManager] = None,
        config_name: str = "fast",
        default_style: SummaryStyle = SummaryStyle.CONCISE
    ):
        """Initialize summarization service.

        Args:
            llm_manager: LLM manager instance
            config_name: LLM config to use
            default_style: Default summary style
        """
        self.llm_manager = llm_manager or get_llm_manager()
        self.config_name = config_name
        self.default_style = default_style
        
        self._style_prompts = {
            SummaryStyle.CONCISE: """Summarize the following text in 2-3 sentences, 
focusing only on the most essential information:

{text}

Provide a concise summary:""",

            SummaryStyle.DETAILED: """Provide a comprehensive summary of the following text,
covering all main points and important details:

{text}

Detailed summary:""",

            SummaryStyle.BULLET: """Summarize the following text as bullet points,
with each bullet covering a key point:

{text}

Bullet point summary:
•""",

            SummaryStyle.EXECUTIVE: """Provide an executive summary of the following text,
highlighting key findings, conclusions, and recommendations:

{text}

Executive Summary:""",

            SummaryStyle.TECHNICAL: """Provide a technical summary of the following text,
focusing on technical details, specifications, and methodologies:

{text}

Technical Summary:"""
        }

    @classmethod
    def get_instance(cls, **kwargs) -> "SummarizationService":
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls(**kwargs)
        return cls._instance

    async def summarize(
        self,
        text: str,
        max_length: int = 150,
        min_length: int = 50,
        style: Optional[SummaryStyle] = None
    ) -> str:
        """Summarize text.

        Args:
            text: Text to summarize
            max_length: Maximum summary length (words)
            min_length: Minimum summary length (words)
            style: Summary style

        Returns:
            Summarized text
        """
        if not text or len(text.split()) < min_length:
            return text
        
        style = style or self.default_style
        
        try:
            result = await self.summarize_with_metadata(
                text, max_length, min_length, style
            )
            return result.summary
        except Exception as e:
            logger.error(f"Summarization failed: {e}")
            # Fallback: simple truncation
            words = text.split()
            return ' '.join(words[:max_length]) + "..."

    async def summarize_with_metadata(
        self,
        text: str,
        max_length: int = 150,
        min_length: int = 50,
        style: Optional[SummaryStyle] = None
    ) -> SummaryResult:
        """Summarize text and return with metadata.

        Args:
            text: Text to summarize
            max_length: Maximum summary length
            min_length: Minimum summary length
            style: Summary style

        Returns:
            SummaryResult with summary and metadata
        """
        style = style or self.default_style
        original_length = len(text.split())
        
        try:
            llm = self.llm_manager.get_llm(self.config_name)
            
            prompt = self._style_prompts[style].format(text=text[:8000])
            prompt += f"\n\nKeep the summary between {min_length} and {max_length} words."
            
            result = await llm.ainvoke(prompt)
            summary = result.content if hasattr(result, 'content') else str(result)
            summary = summary.strip()
            
            summary_length = len(summary.split())
            
            return SummaryResult(
                summary=summary,
                original_length=original_length,
                summary_length=summary_length,
                compression_ratio=summary_length / original_length if original_length > 0 else 1.0,
                style=style
            )
            
        except Exception as e:
            logger.error(f"Summarization failed: {e}")
            # Return truncated text as fallback
            words = text.split()[:max_length]
            fallback = ' '.join(words) + "..."
            return SummaryResult(
                summary=fallback,
                original_length=original_length,
                summary_length=len(words),
                compression_ratio=len(words) / original_length if original_length > 0 else 1.0,
                style=style
            )

    async def summarize_list(
        self,
        texts: List[str],
        max_length: int = 150,
        style: Optional[SummaryStyle] = None
    ) -> List[str]:
        """Summarize list of texts.

        Args:
            texts: List of texts to summarize
            max_length: Maximum summary length

        Returns:
            List of summarized texts
        """
        summaries = []
        for text in texts:
            summary = await self.summarize(text, max_length=max_length, style=style)
            summaries.append(summary)
        return summaries

    async def summarize_documents(
        self,
        documents: List[Dict[str, Any]],
        text_field: str = "text",
        max_length: int = 150,
        style: Optional[SummaryStyle] = None
    ) -> List[Dict[str, Any]]:
        """Summarize documents and add summary field.
        
        Args:
            documents: List of document dictionaries
            text_field: Field containing text
            max_length: Maximum summary length
            style: Summary style
            
        Returns:
            Documents with added summary field
        """
        for doc in documents:
            if text_field in doc:
                doc["summary"] = await self.summarize(
                    doc[text_field], 
                    max_length=max_length,
                    style=style
                )
        return documents

    async def create_combined_summary(
        self,
        texts: List[str],
        max_length: int = 300,
        style: Optional[SummaryStyle] = None
    ) -> str:
        """Create a combined summary from multiple texts.
        
        Args:
            texts: List of texts to combine and summarize
            max_length: Maximum combined summary length
            style: Summary style
            
        Returns:
            Combined summary
        """
        # First, summarize each text briefly
        individual_summaries = await self.summarize_list(
            texts, max_length=100, style=SummaryStyle.CONCISE
        )
        
        # Then create a combined summary
        combined = "\n\n".join(individual_summaries)
        return await self.summarize(combined, max_length=max_length, style=style)

    async def extract_key_points(
        self,
        text: str,
        num_points: int = 5
    ) -> List[str]:
        """Extract key points from text.
        
        Args:
            text: Text to extract from
            num_points: Number of key points
            
        Returns:
            List of key points
        """
        prompt = f"""Extract the {num_points} most important key points from the following text.
Return each point on a new line, starting with a bullet point (•).

Text:
{text[:6000]}

Key Points:
•"""

        try:
            llm = self.llm_manager.get_llm(self.config_name)
            result = await llm.ainvoke(prompt)
            content = result.content if hasattr(result, 'content') else str(result)
            
            # Parse bullet points
            points = []
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('•') or line.startswith('-') or line.startswith('*'):
                    points.append(line.lstrip('•-* ').strip())
                elif line and len(points) < num_points:
                    points.append(line)
            
            return points[:num_points]
            
        except Exception as e:
            logger.error(f"Key point extraction failed: {e}")
            return []

    async def generate_title(
        self,
        text: str,
        max_words: int = 10
    ) -> str:
        """Generate a title for the text.
        
        Args:
            text: Text to title
            max_words: Maximum title words
            
        Returns:
            Generated title
        """
        prompt = f"""Generate a concise, descriptive title (max {max_words} words) for the following text:

{text[:2000]}

Title:"""

        try:
            llm = self.llm_manager.get_llm(self.config_name)
            result = await llm.ainvoke(prompt)
            title = result.content if hasattr(result, 'content') else str(result)
            return title.strip().strip('"\'')
        except Exception as e:
            logger.error(f"Title generation failed: {e}")
            words = text.split()[:max_words]
            return ' '.join(words) + "..."


def get_summarization_service() -> SummarizationService:
    """Get summarization service instance."""
    return SummarizationService.get_instance()
