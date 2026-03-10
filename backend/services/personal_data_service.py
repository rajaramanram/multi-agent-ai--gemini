"""Personal information management service."""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class PersonalDataService:
    """Service for managing personal information."""

    def __init__(self, database_service):
        """Initialize personal data service.

        Args:
            database_service: Database service instance (SQLService)
        """
        self.db = database_service
        logger.info("PersonalDataService initialized")

    async def get_user_info(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user information.

        Args:
            user_id: User ID

        Returns:
            User information dictionary or None if not found
        """
        try:
            query = """
                SELECT id, username, email, is_active, created_at, updated_at
                FROM users
                WHERE id = $1 AND is_active = true
            """
            results = await self.db.execute_query(query, [user_id])
            
            if results:
                user_info = results[0]
                logger.info(f"Retrieved user info for user_id: {user_id}")
                return user_info
            else:
                logger.warning(f"User not found: {user_id}")
                return None
        except Exception as e:
            logger.error(f"Failed to get user info for {user_id}: {e}")
            raise

    async def update_user_info(self, user_id: str, data: Dict[str, Any]) -> bool:
        """Update user information.

        Args:
            user_id: User ID
            data: Data to update (e.g., {'username': 'new_name', 'email': 'new@email.com'})

        Returns:
            True if successful, False otherwise
        """
        try:
            # Filter out fields that shouldn't be updated directly
            allowed_fields = {'username', 'email', 'is_active'}
            filtered_data = {k: v for k, v in data.items() if k in allowed_fields}
            
            if not filtered_data:
                logger.warning(f"No valid fields to update for user {user_id}")
                return False
            
            # Add updated_at timestamp
            from datetime import datetime
            filtered_data['updated_at'] = datetime.now()
            
            updated_count = await self.db.execute_update(
                table='users',
                data=filtered_data,
                where={'id': user_id}
            )
            
            success = updated_count > 0
            if success:
                logger.info(f"Updated user info for user_id: {user_id}")
            else:
                logger.warning(f"No user updated for user_id: {user_id}")
            
            return success
        except Exception as e:
            logger.error(f"Failed to update user info for {user_id}: {e}")
            raise

    async def delete_user_data(self, user_id: str) -> bool:
        """Delete user data (soft delete - marks as inactive).

        Args:
            user_id: User ID

        Returns:
            True if successful, False otherwise
        """
        try:
            # Soft delete: mark user as inactive instead of actually deleting
            from datetime import datetime
            updated_count = await self.db.execute_update(
                table='users',
                data={
                    'is_active': False,
                    'updated_at': datetime.now()
                },
                where={'id': user_id}
            )
            
            success = updated_count > 0
            if success:
                logger.info(f"Soft deleted user data for user_id: {user_id}")
            else:
                logger.warning(f"No user deleted for user_id: {user_id}")
            
            return success
        except Exception as e:
            logger.error(f"Failed to delete user data for {user_id}: {e}")
            raise

