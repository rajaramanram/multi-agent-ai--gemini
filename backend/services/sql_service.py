"""SQL database operations service."""

import logging
from typing import List, Dict, Any, Optional

import asyncpg
from asyncpg.pool import Pool

logger = logging.getLogger(__name__)


class SQLService:
    """Service for SQL database operations."""

    def __init__(self, database_url: str):
        """Initialize SQL service.

        Args:
            database_url: Database connection URL
        """
        self.database_url = database_url
        self._pool: Optional[Pool] = None
        logger.info("SQLService initialized")

    async def _get_pool(self) -> Pool:
        """Get or create connection pool.
        
        Returns:
            Connection pool
        """
        if self._pool is None:
            self._pool = await asyncpg.create_pool(
                self.database_url,
                min_size=5,
                max_size=20,
                command_timeout=60
            )
            logger.info("Database connection pool created")
        return self._pool

    async def execute_query(self, query: str, params: Optional[List] = None) -> List[Dict[str, Any]]:
        """Execute SQL query.

        Args:
            query: SQL query string
            params: Optional query parameters

        Returns:
            Query results as list of dictionaries
        """
        pool = await self._get_pool()
        try:
            async with pool.acquire() as conn:
                if params:
                    rows = await conn.fetch(query, *params)
                else:
                    rows = await conn.fetch(query)
                
                # Convert Record objects to dictionaries
                results = [dict(row) for row in rows]
                logger.info(f"Query executed successfully, returned {len(results)} rows")
                return results
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise

    async def execute_insert(self, table: str, data: Dict[str, Any]) -> int:
        """Execute insert operation.

        Args:
            table: Table name
            data: Data to insert

        Returns:
            ID of inserted row
        """
        pool = await self._get_pool()
        try:
            columns = list(data.keys())
            values = list(data.values())
            placeholders = ', '.join([f'${i+1}' for i in range(len(values))])
            columns_str = ', '.join(columns)
            
            query = f"""
                INSERT INTO {table} ({columns_str})
                VALUES ({placeholders})
                RETURNING id
            """
            
            async with pool.acquire() as conn:
                row = await conn.fetchrow(query, *values)
                inserted_id = row['id'] if row else 0
                logger.info(f"Inserted row into {table} with id {inserted_id}")
                return inserted_id
        except Exception as e:
            logger.error(f"Insert operation failed: {e}")
            raise

    async def execute_update(self, table: str, data: Dict[str, Any], where: Dict[str, Any]) -> int:
        """Execute update operation.

        Args:
            table: Table name
            data: Data to update
            where: Where clause conditions

        Returns:
            Number of updated rows
        """
        pool = await self._get_pool()
        try:
            # Build SET clause
            set_items = []
            values = []
            param_idx = 1
            
            for key, value in data.items():
                set_items.append(f"{key} = ${param_idx}")
                values.append(value)
                param_idx += 1
            
            set_clause = ', '.join(set_items)
            
            # Build WHERE clause
            where_items = []
            for key, value in where.items():
                where_items.append(f"{key} = ${param_idx}")
                values.append(value)
                param_idx += 1
            
            where_clause = ' AND '.join(where_items)
            
            query = f"""
                UPDATE {table}
                SET {set_clause}
                WHERE {where_clause}
            """
            
            async with pool.acquire() as conn:
                result = await conn.execute(query, *values)
                # Extract number of rows from result string like "UPDATE 1"
                updated_count = int(result.split()[-1]) if result else 0
                logger.info(f"Updated {updated_count} rows in {table}")
                return updated_count
        except Exception as e:
            logger.error(f"Update operation failed: {e}")
            raise

    async def execute_delete(self, table: str, where: Dict[str, Any]) -> int:
        """Execute delete operation.

        Args:
            table: Table name
            where: Where clause conditions

        Returns:
            Number of deleted rows
        """
        pool = await self._get_pool()
        try:
            # Build WHERE clause
            where_items = []
            values = []
            param_idx = 1
            
            for key, value in where.items():
                where_items.append(f"{key} = ${param_idx}")
                values.append(value)
                param_idx += 1
            
            where_clause = ' AND '.join(where_items)
            
            query = f"""
                DELETE FROM {table}
                WHERE {where_clause}
            """
            
            async with pool.acquire() as conn:
                result = await conn.execute(query, *values)
                # Extract number of rows from result string like "DELETE 1"
                deleted_count = int(result.split()[-1]) if result else 0
                logger.info(f"Deleted {deleted_count} rows from {table}")
                return deleted_count
        except Exception as e:
            logger.error(f"Delete operation failed: {e}")
            raise

    async def close(self) -> None:
        """Close database connection pool."""
        if self._pool:
            await self._pool.close()
            logger.info("Database connection pool closed")

