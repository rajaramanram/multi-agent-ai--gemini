"""Citation builder service for RAG responses.

Generates proper citations and source attributions
for retrieved documents in RAG responses.
"""

import hashlib
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger(__name__)


class CitationStyle(str, Enum):
    """Citation style options."""
    INLINE = "inline"       # [1], [2] style
    FOOTNOTE = "footnote"   # Superscript footnotes
    MARKDOWN = "markdown"   # Markdown links
    APA = "apa"             # APA academic style
    NUMBERED = "numbered"   # Simple numbered list


@dataclass
class Source:
    """Document source information."""
    id: str
    title: str
    url: Optional[str] = None
    author: Optional[str] = None
    date: Optional[str] = None
    snippet: str = ""
    page: Optional[int] = None
    document_type: str = "document"
    metadata: Dict[str, Any] = field(default_factory=dict)
    relevance_score: float = 1.0
    
    def get_hash(self) -> str:
        """Get unique hash for deduplication."""
        content = f"{self.title}:{self.url or ''}:{self.snippet[:100]}"
        return hashlib.md5(content.encode()).hexdigest()[:8]


@dataclass
class Citation:
    """A citation reference."""
    number: int
    source: Source
    text_reference: str  # The in-text reference, e.g., "[1]"
    full_citation: str   # The full citation text
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "number": self.number,
            "source_id": self.source.id,
            "title": self.source.title,
            "url": self.source.url,
            "text_reference": self.text_reference,
            "full_citation": self.full_citation,
            "relevance_score": self.source.relevance_score
        }


class CitationBuilder:
    """Builder for creating citations in RAG responses.
    
    Features:
    - Multiple citation styles
    - Source deduplication
    - In-text citation insertion
    - Citation list generation
    - Relevance-based ordering
    """

    def __init__(
        self,
        style: CitationStyle = CitationStyle.INLINE,
        deduplicate: bool = True,
        max_citations: int = 10,
        include_snippets: bool = True,
        snippet_max_length: int = 200
    ):
        """Initialize citation builder.

        Args:
            style: Citation style to use
            deduplicate: Whether to deduplicate sources
            max_citations: Maximum number of citations
            include_snippets: Whether to include text snippets
            snippet_max_length: Maximum snippet length
        """
        self.style = style
        self.deduplicate = deduplicate
        self.max_citations = max_citations
        self.include_snippets = include_snippets
        self.snippet_max_length = snippet_max_length
        
        self._sources: List[Source] = []
        self._citations: List[Citation] = []
        self._source_hashes: Set[str] = set()

    def add_source(self, source: Source) -> Optional[int]:
        """Add a source for citation.

        Args:
            source: Source information

        Returns:
            Citation number, or None if duplicate/limit reached
        """
        # Check duplicate
        if self.deduplicate:
            source_hash = source.get_hash()
            if source_hash in self._source_hashes:
                # Return existing citation number
                for i, s in enumerate(self._sources):
                    if s.get_hash() == source_hash:
                        return i + 1
                return None
            self._source_hashes.add(source_hash)
        
        # Check limit
        if len(self._sources) >= self.max_citations:
            return None
        
        self._sources.append(source)
        citation_num = len(self._sources)
        
        # Create citation
        text_ref = self._format_text_reference(citation_num)
        full_citation = self._format_full_citation(source, citation_num)
        
        citation = Citation(
            number=citation_num,
            source=source,
            text_reference=text_ref,
            full_citation=full_citation
        )
        self._citations.append(citation)
        
        return citation_num

    def add_sources_from_search_results(
        self,
        results: List[Dict[str, Any]],
        text_field: str = "text",
        title_field: str = "title",
        url_field: str = "url"
    ) -> List[int]:
        """Add multiple sources from search results.

        Args:
            results: Search result dictionaries
            text_field: Field containing text content
            title_field: Field containing title
            url_field: Field containing URL

        Returns:
            List of citation numbers
        """
        citation_numbers = []
        
        for i, result in enumerate(results):
            metadata = result.get("metadata", {})
            
            source = Source(
                id=str(result.get("id", f"source_{i}")),
                title=metadata.get(title_field, result.get(title_field, f"Source {i+1}")),
                url=metadata.get(url_field, result.get(url_field)),
                snippet=result.get(text_field, "")[:self.snippet_max_length],
                relevance_score=result.get("score", 1.0),
                metadata=metadata,
                document_type=metadata.get("type", "document")
            )
            
            num = self.add_source(source)
            if num:
                citation_numbers.append(num)
        
        return citation_numbers

    def _format_text_reference(self, number: int) -> str:
        """Format in-text citation reference."""
        if self.style == CitationStyle.INLINE:
            return f"[{number}]"
        elif self.style == CitationStyle.FOOTNOTE:
            return f"^{number}"
        elif self.style == CitationStyle.MARKDOWN:
            return f"[[{number}]]"
        elif self.style == CitationStyle.NUMBERED:
            return f"({number})"
        else:
            return f"[{number}]"

    def _format_full_citation(self, source: Source, number: int) -> str:
        """Format full citation text."""
        if self.style == CitationStyle.APA:
            return self._format_apa_citation(source)
        
        parts = [f"[{number}]"]
        
        if source.title:
            parts.append(source.title)
        
        if source.author:
            parts.append(f"by {source.author}")
        
        if source.date:
            parts.append(f"({source.date})")
        
        if source.url:
            parts.append(f"- {source.url}")
        
        if self.include_snippets and source.snippet:
            snippet = source.snippet
            if len(snippet) > self.snippet_max_length:
                snippet = snippet[:self.snippet_max_length] + "..."
            parts.append(f'"{snippet}"')
        
        return " ".join(parts)

    def _format_apa_citation(self, source: Source) -> str:
        """Format citation in APA style."""
        parts = []
        
        if source.author:
            parts.append(f"{source.author}.")
        
        if source.date:
            parts.append(f"({source.date}).")
        else:
            parts.append("(n.d.).")
        
        if source.title:
            parts.append(f"*{source.title}*.")
        
        if source.url:
            parts.append(f"Retrieved from {source.url}")
        
        return " ".join(parts)

    def insert_citations_in_text(
        self,
        text: str,
        source_indices: List[int],
        positions: Optional[List[int]] = None
    ) -> str:
        """Insert citation references into text.

        Args:
            text: Original text
            source_indices: List of source citation numbers
            positions: Optional specific positions for citations

        Returns:
            Text with citations inserted
        """
        if not source_indices:
            return text
        
        if positions:
            # Insert at specific positions (from end to start to preserve indices)
            result = text
            for pos, source_idx in sorted(zip(positions, source_indices), reverse=True):
                if 1 <= source_idx <= len(self._citations):
                    citation = self._citations[source_idx - 1]
                    result = result[:pos] + citation.text_reference + result[pos:]
            return result
        else:
            # Append all citations at the end
            refs = [self._citations[i - 1].text_reference 
                    for i in source_indices 
                    if 1 <= i <= len(self._citations)]
            if refs:
                return f"{text.rstrip()} {' '.join(refs)}"
            return text

    def get_citation_list(
        self,
        format_type: str = "markdown",
        sort_by_relevance: bool = True
    ) -> str:
        """Generate formatted citation list.

        Args:
            format_type: Output format (markdown, plain, html)
            sort_by_relevance: Sort by relevance score

        Returns:
            Formatted citation list
        """
        citations = self._citations.copy()
        
        if sort_by_relevance:
            citations.sort(key=lambda c: c.source.relevance_score, reverse=True)
        
        if format_type == "markdown":
            return self._format_markdown_list(citations)
        elif format_type == "html":
            return self._format_html_list(citations)
        else:
            return self._format_plain_list(citations)

    def _format_markdown_list(self, citations: List[Citation]) -> str:
        """Format as markdown list."""
        lines = ["## Sources", ""]
        
        for citation in citations:
            source = citation.source
            if source.url:
                lines.append(f"**[{citation.number}]** [{source.title}]({source.url})")
            else:
                lines.append(f"**[{citation.number}]** {source.title}")
            
            if source.snippet and self.include_snippets:
                lines.append(f"   > {source.snippet[:150]}...")
            
            lines.append("")
        
        return "\n".join(lines)

    def _format_html_list(self, citations: List[Citation]) -> str:
        """Format as HTML list."""
        lines = ["<div class='citations'>", "<h3>Sources</h3>", "<ol>"]
        
        for citation in citations:
            source = citation.source
            if source.url:
                lines.append(f'<li><a href="{source.url}">{source.title}</a></li>')
            else:
                lines.append(f"<li>{source.title}</li>")
        
        lines.extend(["</ol>", "</div>"])
        return "\n".join(lines)

    def _format_plain_list(self, citations: List[Citation]) -> str:
        """Format as plain text list."""
        lines = ["Sources:", ""]
        
        for citation in citations:
            lines.append(citation.full_citation)
        
        return "\n".join(lines)

    def get_citations(self) -> List[Dict[str, Any]]:
        """Get all citations as dictionaries."""
        return [c.to_dict() for c in self._citations]

    def get_sources(self) -> List[Source]:
        """Get all added sources."""
        return self._sources.copy()

    def clear(self):
        """Clear all sources and citations."""
        self._sources = []
        self._citations = []
        self._source_hashes = set()

    async def build_citations(
        self,
        response: str,
        sources: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Build citations for response (async compatibility).

        Args:
            response: Response text
            sources: List of source documents

        Returns:
            Response with citations
        """
        return self.build_response_with_citations(response, sources)

    def build_response_with_citations(
        self,
        response_text: str,
        search_results: List[Dict[str, Any]],
        auto_cite: bool = True
    ) -> Dict[str, Any]:
        """Build a complete response with citations.

        Args:
            response_text: The AI-generated response
            search_results: Search results to cite
            auto_cite: Auto-insert citation references

        Returns:
            Response with citations included
        """
        self.clear()
        
        # Add sources from search results
        citation_nums = self.add_sources_from_search_results(search_results)
        
        # Insert citations in text if auto-cite
        cited_text = response_text
        if auto_cite and citation_nums:
            # Simple approach: add all citations at the end
            cited_text = self.insert_citations_in_text(response_text, citation_nums)
        
        return {
            "response": cited_text,
            "text": cited_text,
            "citations": self.get_citations(),
            "sources": self.get_citation_list(format_type="markdown"),
            "source_count": len(self._sources)
        }


def create_citation_builder(
    style: CitationStyle = CitationStyle.INLINE,
    **kwargs
) -> CitationBuilder:
    """Factory function to create a citation builder.
    
    Args:
        style: Citation style
        **kwargs: Additional configuration
        
    Returns:
        CitationBuilder instance
    """
    return CitationBuilder(style=style, **kwargs)
