"""Follow-up question generator service.

Generates contextually relevant follow-up questions
based on the conversation and response content.
"""

import logging
import re
from typing import Any, Dict, List, Optional

from config.llm import LLMManager, get_llm_manager

logger = logging.getLogger(__name__)


class FollowUpGenerator:
    """Service for generating follow-up questions.
    
    Uses LLM to generate contextually relevant follow-up
    questions based on the response and conversation history.
    """

    _instance: Optional["FollowUpGenerator"] = None

    def __init__(
        self,
        llm_manager: Optional[LLMManager] = None,
        config_name: str = "fast",
        num_questions: int = 3,
        include_clarifications: bool = True
    ):
        """Initialize follow-up generator.

        Args:
            llm_manager: LLM manager instance
            config_name: LLM config to use (fast recommended)
            num_questions: Default number of questions
            include_clarifications: Include clarification questions
        """
        self.llm_manager = llm_manager or get_llm_manager()
        self.config_name = config_name
        self.default_num_questions = num_questions
        self.include_clarifications = include_clarifications
        
        self._prompt_template = """Based on the following response, generate {num_questions} relevant follow-up questions that the user might want to ask next.

Response:
{response}

{context_section}

Requirements:
- Questions should be directly related to the response content
- Questions should help deepen understanding of the topic
- Questions should be concise and clear
- Include a mix of exploratory and clarification questions
{clarification_note}

Return ONLY the questions, one per line, numbered 1-{num_questions}.
Do not include any other text or explanations."""

    @classmethod
    def get_instance(cls, **kwargs) -> "FollowUpGenerator":
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls(**kwargs)
        return cls._instance

    async def generate_followups(
        self,
        response: str,
        context: str = "",
        num_questions: int = 3,
        user_query: Optional[str] = None,
        topics: Optional[List[str]] = None
    ) -> List[str]:
        """Generate follow-up questions.

        Args:
            response: Response text
            context: Optional context
            num_questions: Number of questions to generate
            user_query: Original user query
            topics: Specific topics to focus on

        Returns:
            List of follow-up questions
        """
        try:
            llm = self.llm_manager.get_llm(self.config_name)
            
            # Build context section
            context_parts = []
            if context:
                context_parts.append(f"Additional Context:\n{context}")
            if user_query:
                context_parts.append(f"Original Question: {user_query}")
            if topics:
                context_parts.append(f"Related Topics: {', '.join(topics)}")
            
            context_section = "\n\n".join(context_parts) if context_parts else ""
            
            clarification_note = (
                "- Include at least one clarification question" 
                if self.include_clarifications else ""
            )
            
            prompt = self._prompt_template.format(
                response=response[:2000],  # Limit response length
                num_questions=num_questions,
                context_section=context_section,
                clarification_note=clarification_note
            )
            
            result = await llm.ainvoke(prompt)
            content = result.content if hasattr(result, 'content') else str(result)
            
            questions = self._parse_questions(content, num_questions)
            
            if not questions:
                questions = self._generate_fallback_questions(response, num_questions)
            
            return questions[:num_questions]
            
        except Exception as e:
            logger.error(f"Failed to generate follow-ups: {e}")
            return self._generate_fallback_questions(response, num_questions)

    def _parse_questions(self, text: str, expected_count: int) -> List[str]:
        """Parse questions from LLM response.
        
        Args:
            text: LLM response text
            expected_count: Expected number of questions
            
        Returns:
            List of parsed questions
        """
        questions = []
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Remove numbering patterns
            line = re.sub(r'^[\d]+[.):\s]+', '', line)
            line = re.sub(r'^[-•*]\s*', '', line)
            
            # Ensure it's a question
            if line and '?' in line:
                questions.append(line)
            elif line and len(line) > 10:
                # Add question mark if missing
                questions.append(line + '?')
        
        return questions

    def _generate_fallback_questions(
        self,
        response: str,
        num_questions: int
    ) -> List[str]:
        """Generate fallback questions using heuristics.
        
        Args:
            response: Response text
            num_questions: Number of questions
            
        Returns:
            List of fallback questions
        """
        fallbacks = [
            "Can you explain this in more detail?",
            "What are the practical applications of this?",
            "Are there any alternatives to consider?",
            "What are the potential challenges or limitations?",
            "How does this compare to other approaches?",
            "Can you provide an example?",
            "What should I do next?",
            "Are there any best practices to follow?"
        ]
        
        # Try to extract key terms for more specific questions
        words = response.split()
        key_terms = [w for w in words if len(w) > 6 and w.isalpha()][:3]
        
        if key_terms:
            fallbacks.insert(0, f"Can you tell me more about {key_terms[0].lower()}?")
        
        return fallbacks[:num_questions]

    async def generate_topic_questions(
        self,
        topic: str,
        num_questions: int = 5
    ) -> List[str]:
        """Generate questions about a specific topic.
        
        Args:
            topic: Topic to generate questions about
            num_questions: Number of questions
            
        Returns:
            List of topic questions
        """
        prompt = f"""Generate {num_questions} insightful questions about the topic: "{topic}"

The questions should:
- Cover different aspects of the topic
- Range from basic to advanced
- Be clear and specific

Return ONLY the questions, one per line, numbered 1-{num_questions}."""

        try:
            llm = self.llm_manager.get_llm(self.config_name)
            result = await llm.ainvoke(prompt)
            content = result.content if hasattr(result, 'content') else str(result)
            return self._parse_questions(content, num_questions)
        except Exception as e:
            logger.error(f"Failed to generate topic questions: {e}")
            return [f"What is {topic}?", f"How does {topic} work?"]

    async def generate_clarification_questions(
        self,
        ambiguous_query: str,
        num_questions: int = 3
    ) -> List[str]:
        """Generate clarification questions for ambiguous queries.
        
        Args:
            ambiguous_query: The ambiguous user query
            num_questions: Number of clarification questions
            
        Returns:
            List of clarification questions
        """
        prompt = f"""The user asked: "{ambiguous_query}"

This query seems ambiguous or could have multiple interpretations.
Generate {num_questions} clarification questions to better understand what the user is looking for.

The questions should:
- Help narrow down the user's intent
- Be polite and helpful
- Cover different possible interpretations

Return ONLY the questions, one per line, numbered 1-{num_questions}."""

        try:
            llm = self.llm_manager.get_llm(self.config_name)
            result = await llm.ainvoke(prompt)
            content = result.content if hasattr(result, 'content') else str(result)
            return self._parse_questions(content, num_questions)
        except Exception as e:
            logger.error(f"Failed to generate clarification questions: {e}")
            return [
                "Could you provide more details about what you're looking for?",
                "What specific aspect are you interested in?",
                "Can you give me more context about your question?"
            ][:num_questions]


def get_followup_generator() -> FollowUpGenerator:
    """Get follow-up generator instance."""
    return FollowUpGenerator.get_instance()
