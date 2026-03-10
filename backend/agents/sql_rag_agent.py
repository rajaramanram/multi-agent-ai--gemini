"""SQL RAG agent implementation (Tool 3).

This agent handles natural language queries against SQL databases,
converting user questions into SQL queries and returning formatted results.
"""

import logging
import re
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple

from langchain.agents import create_sql_agent
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import PromptTemplate
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine

from agents.base_agent import (
    AgentContext,
    AgentResponse,
    AgentStatus,
    BaseAgent,
)
from config.llm import LLMConfig, get_llm
from config.settings import settings
from services.cache_service import CacheService, get_cache_service

logger = logging.getLogger(__name__)


# SQL Agent system prompt
SQL_AGENT_PROMPT = """You are an expert SQL analyst. Given a user's question about data,
you will generate and execute SQL queries to find the answer.

IMPORTANT GUIDELINES:
1. Always use proper SQL syntax for the database type
2. Use appropriate JOINs when data spans multiple tables
3. Limit results to prevent overwhelming output (default LIMIT 100)
4. Format dates and numbers appropriately
5. Handle NULL values gracefully
6. NEVER modify data - only SELECT queries are allowed
7. Explain your query logic when appropriate

Database Schema Information:
{schema_info}

When answering, provide:
1. A brief explanation of what you're querying
2. The SQL query used
3. The results in a clear format
4. Any insights or observations about the data

Question: {input}
{agent_scratchpad}"""


class SQLRAGAgent(BaseAgent):
    """SQL RAG agent for database queries.

    This is Tool 3: SQL RAG Agent for querying structured data from databases.
    
    Features:
    - Natural language to SQL conversion
    - Schema-aware query generation
    - Query result formatting
    - SQL injection prevention
    - Query caching
    - Multiple database support
    """

    # Dangerous SQL patterns to block
    DANGEROUS_PATTERNS = [
        r"\bDROP\s+",
        r"\bDELETE\s+",
        r"\bTRUNCATE\s+",
        r"\bINSERT\s+",
        r"\bUPDATE\s+",
        r"\bALTER\s+",
        r"\bCREATE\s+",
        r"\bGRANT\s+",
        r"\bREVOKE\s+",
        r"\bEXEC\s*\(",
        r";\s*--",
        r"/\*.*\*/",
    ]

    def __init__(
        self,
        database_url: Optional[str] = None,
        llm_config: Optional[LLMConfig] = None,
        cache_service: Optional[CacheService] = None,
        enable_cache: bool = True,
        cache_ttl: int = 1800,
        max_results: int = 100,
        include_tables: Optional[List[str]] = None,
        exclude_tables: Optional[List[str]] = None,
        sample_rows_in_table_info: int = 3,
        **kwargs
    ):
        """Initialize the SQL RAG agent.
        
        Args:
            database_url: Database connection URL
            llm_config: LLM configuration
            cache_service: Cache service
            enable_cache: Whether to cache query results
            cache_ttl: Cache TTL in seconds
            max_results: Maximum rows to return
            include_tables: Tables to include (None = all)
            exclude_tables: Tables to exclude
            sample_rows_in_table_info: Sample rows for schema info
            **kwargs: Additional BaseAgent arguments
        """
        super().__init__(
            name="SQL RAG Agent",
            description="Agent for querying databases using natural language",
            **kwargs
        )
        
        self.database_url = database_url or settings.database_url
        self.llm_config = llm_config or LLMConfig()
        self.cache_service = cache_service
        self.enable_cache = enable_cache
        self.cache_ttl = cache_ttl
        self.max_results = max_results
        self.include_tables = include_tables
        self.exclude_tables = exclude_tables  # Don't set default - let it be None
        self.sample_rows = sample_rows_in_table_info
        
        self._db: Optional[SQLDatabase] = None
        self._engine: Optional[Engine] = None
        self._agent = None
        self._schema_info: Optional[str] = None

    async def initialize(self) -> None:
        """Initialize database connection and agent."""
        await super().initialize()
        
        # Initialize cache service
        if self.cache_service is None and self.enable_cache:
            self.cache_service = get_cache_service()
        
        # Create database connection
        self._engine = create_engine(self.database_url)
        
        # Create SQLDatabase for LangChain
        self._db = SQLDatabase(
            engine=self._engine,
            include_tables=self.include_tables,
            ignore_tables=self.exclude_tables,
            sample_rows_in_table_info=self.sample_rows
        )
        
        # Cache schema info
        self._schema_info = self._db.get_table_info()
        
        # Create SQL toolkit and agent
        llm = self.llm_config.get_llm()
        toolkit = SQLDatabaseToolkit(db=self._db, llm=llm)
        
        # Use zero-shot-react-description for Gemini compatibility
        # (openai-tools only works with OpenAI models)
        # Note: zero-shot-react-description doesn't support custom prefix
        self._agent = create_sql_agent(
            llm=llm,
            toolkit=toolkit,
            verbose=settings.debug,
            agent_type="zero-shot-react-description",
            max_iterations=10
        )
        
        self._logger.info(f"SQL RAG agent initialized with tables: {self._get_table_names()}")

    def _get_table_names(self) -> List[str]:
        """Get available table names.
        
        Returns:
            List of table names
        """
        if self._engine:
            inspector = inspect(self._engine)
            tables = inspector.get_table_names()
            if self.exclude_tables:
                tables = [t for t in tables if t not in self.exclude_tables]
            if self.include_tables:
                tables = [t for t in tables if t in self.include_tables]
            return tables
        return []

    def _is_safe_query(self, query: str) -> Tuple[bool, Optional[str]]:
        """Check if query is safe to execute.
        
        Args:
            query: SQL query string
            
        Returns:
            Tuple of (is_safe, error_message)
        """
        query_upper = query.upper()
        
        for pattern in self.DANGEROUS_PATTERNS:
            if re.search(pattern, query_upper, re.IGNORECASE):
                return False, f"Blocked dangerous SQL pattern: {pattern}"
        
        return True, None

    async def _execute_safe_query(
        self,
        query: str,
        limit: Optional[int] = None
    ) -> Tuple[List[Dict], Optional[str]]:
        """Execute a safe SELECT query.
        
        Args:
            query: SQL query
            limit: Optional result limit
            
        Returns:
            Tuple of (results, error_message)
        """
        # Validate query safety
        is_safe, error = self._is_safe_query(query)
        if not is_safe:
            return [], error
        
        # Ensure query has a limit
        limit = limit or self.max_results
        if "LIMIT" not in query.upper():
            query = f"{query.rstrip(';')} LIMIT {limit}"
        
        try:
            with self._engine.connect() as conn:
                result = conn.execute(text(query))
                columns = result.keys()
                rows = [dict(zip(columns, row)) for row in result.fetchall()]
                return rows, None
        except Exception as e:
            return [], str(e)

    async def _process_impl(
        self,
        query: str,
        context: AgentContext
    ) -> AgentResponse:
        """Process natural language query against database.

        Args:
            query: Input query string
            context: Agent context

        Returns:
            AgentResponse with results
        """
        # Check cache
        cache_key = f"sql_rag:{hash(query)}"
        if self.enable_cache and self.cache_service:
            cached = await self.cache_service.get(cache_key)
            if cached:
                self._logger.info("Returning cached SQL result")
                return AgentResponse(
                    agent_name=self.name,
                    query=query,
                    response=cached["response"],
                    status=AgentStatus.SUCCESS,
                    metadata={"cached": True, **cached.get("metadata", {})}
                )
        
        # Ensure initialized
        if self._agent is None:
            await self.initialize()
        
        try:
            # Execute agent
            result = await self._agent.ainvoke({
                "input": query
            })
            
            response_text = result.get("output", "")
            
            # Extract SQL query if present
            sql_query = self._extract_sql(response_text)
            
            response = AgentResponse(
                agent_name=self.name,
                query=query,
                response=response_text,
                status=AgentStatus.SUCCESS,
                metadata={
                    "sql_query": sql_query,
                    "tables_available": self._get_table_names()
                }
            )
            
            # Cache successful response
            if self.enable_cache and self.cache_service:
                await self.cache_service.set(
                    cache_key,
                    {
                        "response": response_text,
                        "metadata": {"sql_query": sql_query}
                    },
                    ttl=self.cache_ttl
                )
            
            return response
            
        except Exception as e:
            self._logger.error(f"SQL agent error: {e}")
            return AgentResponse(
                agent_name=self.name,
                query=query,
                response=f"I encountered an error querying the database: {str(e)}",
                status=AgentStatus.ERROR,
                error=str(e)
            )

    def _extract_sql(self, text: str) -> Optional[str]:
        """Extract SQL query from response text.
        
        Args:
            text: Response text
            
        Returns:
            Extracted SQL query or None
        """
        # Try to find SQL in code blocks
        sql_pattern = r"```sql\s*(.*?)\s*```"
        match = re.search(sql_pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        # Try to find SELECT statements
        select_pattern = r"(SELECT\s+.*?(?:;|$))"
        match = re.search(select_pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        return None

    async def get_schema_info(self) -> Dict[str, Any]:
        """Get database schema information.
        
        Returns:
            Dict with schema details
        """
        if self._engine is None:
            await self.initialize()
        
        inspector = inspect(self._engine)
        schema = {}
        
        for table_name in self._get_table_names():
            columns = []
            for column in inspector.get_columns(table_name):
                columns.append({
                    "name": column["name"],
                    "type": str(column["type"]),
                    "nullable": column.get("nullable", True)
                })
            
            primary_keys = inspector.get_pk_constraint(table_name)
            foreign_keys = inspector.get_foreign_keys(table_name)
            
            schema[table_name] = {
                "columns": columns,
                "primary_keys": primary_keys.get("constrained_columns", []),
                "foreign_keys": foreign_keys
            }
        
        return schema

    async def direct_query(
        self,
        sql: str,
        params: Optional[Dict] = None
    ) -> AgentResponse:
        """Execute a direct SQL query (SELECT only).
        
        Args:
            sql: SQL query
            params: Query parameters
            
        Returns:
            AgentResponse with results
        """
        if self._engine is None:
            await self.initialize()
        
        # Validate query
        is_safe, error = self._is_safe_query(sql)
        if not is_safe:
            return AgentResponse(
                agent_name=self.name,
                query=sql,
                response=f"Query blocked: {error}",
                status=AgentStatus.ERROR,
                error=error
            )
        
        results, error = await self._execute_safe_query(sql)
        
        if error:
            return AgentResponse(
                agent_name=self.name,
                query=sql,
                response=f"Query error: {error}",
                status=AgentStatus.ERROR,
                error=error
            )
        
        # Format results
        if not results:
            response_text = "Query executed successfully but returned no results."
        else:
            response_text = self._format_results(results)
        
        return AgentResponse(
            agent_name=self.name,
            query=sql,
            response=response_text,
            status=AgentStatus.SUCCESS,
            metadata={
                "row_count": len(results),
                "sql_query": sql
            }
        )

    def _format_results(self, results: List[Dict]) -> str:
        """Format query results as readable text.
        
        Args:
            results: Query results
            
        Returns:
            Formatted string
        """
        if not results:
            return "No results found."
        
        # Create markdown table
        if len(results) > 0:
            headers = list(results[0].keys())
            rows = []
            
            # Header row
            rows.append("| " + " | ".join(str(h) for h in headers) + " |")
            rows.append("| " + " | ".join("---" for _ in headers) + " |")
            
            # Data rows (limit to 20 for readability)
            for row in results[:20]:
                row_values = [str(row.get(h, ""))[:50] for h in headers]
                rows.append("| " + " | ".join(row_values) + " |")
            
            if len(results) > 20:
                rows.append(f"\n... and {len(results) - 20} more rows")
            
            return "\n".join(rows)
        
        return str(results)

    def can_handle(self, query: str, context: Optional[AgentContext] = None) -> float:
        """Determine confidence for handling query.
        
        Args:
            query: Input query
            context: Optional context
            
        Returns:
            Confidence score 0.0-1.0
        """
        try:
            confidence = 0.2  # Lower base to make keywords more important
            query_lower = query.lower()
            
            # Strong SQL indicators - BOOST CONFIDENCE
            sql_keywords = ["database", "sql", "query", "table", "records", "rows", 
                           "select", "from", "where", "join", "count", "sum", "average"]
            if any(kw in query_lower for kw in sql_keywords):
                confidence += 0.6  # Increased from 0.4
            
            # Data analysis indicators - BOOST CONFIDENCE
            data_keywords = ["how many", "list all", "show me", "get all", "find all",
                            "total", "aggregate", "group by", "list", "show all"]
            if any(kw in query_lower for kw in data_keywords):
                confidence += 0.5  # Increased from 0.2
            
            # Reference to common database entities
            entity_keywords = ["users", "products", "orders", "customers", "items", 
                             "transactions", "sales", "inventory"]
            if any(kw in query_lower for kw in entity_keywords):
                confidence += 0.4  # NEW: boost for common table names
            
            # Reference to tables
            if self._db:
                table_names = self._get_table_names()
                if any(table.lower() in query_lower for table in table_names):
                    confidence += 0.3
            
            return min(max(confidence, 0.0), 1.0)
            
        except Exception as e:
            logger.warning(f"SQLRAGAgent check failed: {e}")
            return 0.0

    async def cleanup(self) -> None:
        """Clean up database connections."""
        if self._engine:
            self._engine.dispose()
            self._engine = None
        self._db = None
        self._agent = None
        await super().cleanup()
