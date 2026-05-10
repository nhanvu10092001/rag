import uuid
import json
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy import text
from sqlalchemy.orm import Session

from .models import ChatThread, ChatMessage
from .schemas import ThreadResponse, ChatMessageHistory
from logs import logger


class ChatThreadManager:
    @staticmethod
    async def create_thread(user_id: str, db: Session, title: Optional[str] = None, system_prompt: Optional[str] = None, team_id: Optional[int] = None) -> str:
        """Create a new chat thread for a user or team"""
        thread_id = str(uuid.uuid4())
        thread_title = title or f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"

        logger.info(f"Creating new thread for user {user_id} with title '{thread_title}'")

        thread = ChatThread(
            thread_id=thread_id,
            user_id=user_id,
            title=thread_title,
            system_prompt=system_prompt,
            team_id=team_id,
            is_active=True,
        )

        try:
            db.add(thread)
            db.commit()
            logger.info(f"Successfully created thread {thread_id} for user {user_id}")
            return thread_id
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create thread for user {user_id}: {str(e)}")
            raise

    @staticmethod
    async def get_user_threads(user_id: str, db: Session) -> List[ThreadResponse]:
        """Get all active threads for a user"""
        logger.debug(f"Fetching threads for user {user_id}")

        query = text("""
        SELECT
            ct.thread_id,
            ct.title,
            ct.system_prompt,
            ct.conversation_summary,
            ct.created_at,
            ct.updated_at,
            COUNT(cm.id) as message_count
        FROM chat_threads ct
        LEFT JOIN chat_messages cm ON ct.thread_id = cm.thread_id
        LEFT JOIN team_members tm ON ct.team_id = tm.team_id AND tm.user_id = :user_id_int
        WHERE (ct.user_id = :user_id OR tm.user_id IS NOT NULL) AND ct.is_active = true
        GROUP BY ct.thread_id, ct.title, ct.system_prompt, ct.conversation_summary, ct.created_at, ct.updated_at
        ORDER BY ct.updated_at DESC
        """)

        try:
            user_id_int = int(user_id)
            rows = db.execute(query, {"user_id": user_id, "user_id_int": user_id_int}).fetchall()
            logger.info(f"Found {len(rows)} active threads for user {user_id}")

            return [
                ThreadResponse(
                    thread_id=row.thread_id,
                    title=row.title,
                    system_prompt=row.system_prompt,
                    conversation_summary=row.conversation_summary,
                    created_at=row.created_at,
                    message_count=row.message_count,
                )
                for row in rows
            ]
        except Exception as e:
            logger.error(f"Failed to fetch threads for user {user_id}: {str(e)}")
            raise

    @staticmethod
    async def get_thread_messages(
        thread_id: str, user_id: str, db: Session
    ) -> List[ChatMessageHistory]:
        """Get all messages in a thread for a specific user"""
        # Verify thread belongs to the user
        thread = (
            db.query(ChatThread)
            .filter(
                ChatThread.thread_id == thread_id,
                ChatThread.user_id == user_id,
                ChatThread.is_active == True,
            )
            .first()
        )

        if not thread:
            raise ValueError("Thread not found or access denied")

        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.thread_id == thread_id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )

        return [
            ChatMessageHistory(
                id=msg.id,
                role=msg.role,
                content=msg.content,
                created_at=msg.created_at,
                metadata=json.loads(msg.message_metadata)
                if msg.message_metadata
                else None,
            )
            for msg in messages
        ]

    @staticmethod
    async def add_message(
        thread_id: str,
        role: str,
        content: str,
        db: Session,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add a message to a thread"""
        logger.debug(
            f"Adding {role} message to thread {thread_id}, content length: {len(content)}"
        )

        try:
            message = ChatMessage(
                thread_id=thread_id,
                role=role,
                content=content,
                message_metadata=json.dumps(metadata) if metadata else None,
            )

            db.add(message)

            # Update thread's updated_at timestamp
            thread = (
                db.query(ChatThread)
                .filter(ChatThread.thread_id == thread_id)
                .first()
            )
            if thread:
                thread.updated_at = datetime.now()
                db.commit()
                logger.debug(f"Successfully added {role} message to thread {thread_id}")
            else:
                db.rollback()
                logger.error(f"Thread {thread_id} not found when adding message")
                raise ValueError(f"Thread {thread_id} not found")
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to add message to thread {thread_id}: {str(e)}")
            raise

    @staticmethod
    async def verify_thread_access(thread_id: str, user_id: str, db: Session) -> bool:
        """Verify if a user has access to a specific thread"""
        thread = (
            db.query(ChatThread)
            .filter(
                ChatThread.thread_id == thread_id,
                ChatThread.is_active == True,
            )
            .first()
        )
        if not thread:
            return False
            
        if thread.user_id == user_id:
            return True
            
        if thread.team_id:
            from services.team_service import check_user_access
            return check_user_access(thread.team_id, int(user_id), db)
            
        return False

    @staticmethod
    async def rename_thread(thread_id: str, new_title: str, user_id: str, db: Session) -> bool:
        """Rename a thread title if the user owns the thread.

        Returns True on success, False if access denied.
        """
        # Verify ownership
        if not await ChatThreadManager.verify_thread_access(thread_id, user_id, db):
            return False
        try:
            thread = (
                db.query(ChatThread)
                .filter(ChatThread.thread_id == thread_id)
                .first()
            )
            if not thread:
                return False
            thread.title = new_title
            thread.updated_at = datetime.now()
            db.commit()
            logger.info(f"Thread {thread_id} renamed to '{new_title}' by user {user_id}")
            return True
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to rename thread {thread_id}: {str(e)}")
            raise

    @staticmethod
    async def update_thread(
        thread_id: str, user_id: str, db: Session,
        title: Optional[str] = None, system_prompt: Optional[str] = ...,
    ) -> bool:
        """Update thread properties (title, system_prompt).

        For `system_prompt`, use `None` to clear it, `...` (Ellipsis / not passed)
        to leave it unchanged, or a string to set it.
        Returns True on success, False if access denied.
        """
        if not await ChatThreadManager.verify_thread_access(thread_id, user_id, db):
            return False
        try:
            thread = (
                db.query(ChatThread)
                .filter(ChatThread.thread_id == thread_id)
                .first()
            )
            if not thread:
                return False
            if title is not None:
                thread.title = title
            if system_prompt is not ...:
                thread.system_prompt = system_prompt
            thread.updated_at = datetime.now()
            db.commit()
            logger.info(f"Thread {thread_id} updated by user {user_id}")
            return True
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update thread {thread_id}: {str(e)}")
            raise

    @staticmethod
    async def get_thread_system_prompt(thread_id: str, db: Session) -> Optional[str]:
        """Return the custom system prompt for a thread, or None."""
        thread = (
            db.query(ChatThread.system_prompt)
            .filter(ChatThread.thread_id == thread_id, ChatThread.is_active == True)
            .first()
        )
        return thread.system_prompt if thread else None

    @staticmethod
    async def get_thread_summary(thread_id: str, db: Session) -> Optional[str]:
        """Return the conversation summary for a thread, or None."""
        thread = (
            db.query(ChatThread.conversation_summary)
            .filter(ChatThread.thread_id == thread_id, ChatThread.is_active == True)
            .first()
        )
        return thread.conversation_summary if thread else None

    @staticmethod
    async def update_thread_summary(thread_id: str, summary: str, db: Session) -> None:
        """Update the conversation summary for a thread."""
        thread = (
            db.query(ChatThread)
            .filter(ChatThread.thread_id == thread_id)
            .first()
        )
        if thread:
            thread.conversation_summary = summary
            db.commit()
            logger.info(f"Updated conversation summary for thread {thread_id} ({len(summary)} chars)")


    @staticmethod
    async def delete_thread(thread_id: str, user_id: str, db: Session) -> bool:
        """Soft delete a thread (mark as inactive)"""
        if not await ChatThreadManager.verify_thread_access(thread_id, user_id, db):
            return False

        try:
            thread = (
                db.query(ChatThread)
                .filter(ChatThread.thread_id == thread_id)
                .first()
            )
            if thread:
                thread.is_active = False
                db.commit()
                return True
            return False
        except Exception:
            db.rollback()
            raise

    @staticmethod
    async def search_messages(
        user_id: str, query: str, db: Session, limit: int = 30
    ) -> list:
        """Search messages across all active threads for a user.

        Uses ILIKE for case-insensitive partial matching.
        Returns messages joined with their thread title.
        """
        from .schemas import MessageSearchResponse

        search_query = text("""
        SELECT
            cm.id,
            cm.thread_id,
            ct.title AS thread_title,
            cm.role,
            cm.content,
            cm.created_at
        FROM chat_messages cm
        INNER JOIN chat_threads ct
            ON cm.thread_id = ct.thread_id
        WHERE ct.user_id = :user_id
          AND ct.is_active = true
          AND cm.content ILIKE :pattern
        ORDER BY cm.created_at DESC
        LIMIT :limit
        """)

        try:
            rows = db.execute(
                search_query,
                {"user_id": user_id, "pattern": f"%{query}%", "limit": limit},
            ).fetchall()

            logger.info(
                f"Search for '{query}' by user {user_id}: found {len(rows)} results"
            )

            return [
                MessageSearchResponse(
                    id=row.id,
                    thread_id=row.thread_id,
                    thread_title=row.thread_title,
                    role=row.role,
                    content=row.content,
                    created_at=row.created_at,
                )
                for row in rows
            ]
        except Exception as e:
            logger.error(f"Search failed for user {user_id}: {str(e)}")
            raise


thread_manager = ChatThreadManager()
