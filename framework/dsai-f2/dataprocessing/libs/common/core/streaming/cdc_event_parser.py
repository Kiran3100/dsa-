"""
CDC Event Parser
----------------
Database-agnostic parser for Debezium CDC events.
Normalizes events from any Debezium-compatible source.
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum
import json
import logging

logger = logging.getLogger(__name__)


class CdcOperation(str, Enum):
    """CDC operation types (Debezium standard)"""
    CREATE = "c"  # Insert
    UPDATE = "u"  # Update
    DELETE = "d"  # Delete
    READ = "r"    # Initial snapshot read
    TRUNCATE = "t"  # Table truncate


@dataclass
class CdcEvent:
    """
    Normalized CDC event structure.
    Database-agnostic representation of change data.
    """
    operation: CdcOperation
    before: Optional[Dict[str, Any]]  # State before change (for UPDATE/DELETE)
    after: Optional[Dict[str, Any]]   # State after change (for CREATE/UPDATE)
    source: Dict[str, Any]            # Source metadata (db, table, timestamp, etc.)
    transaction: Optional[Dict[str, Any]]  # Transaction metadata
    
    # Extracted metadata for convenience
    database: str
    table: str
    timestamp_ms: int
    
    # Original raw event for debugging
    raw_event: Dict[str, Any]


class CdcEventParser:
    """
    Parses Debezium CDC events into normalized CdcEvent objects.
    Works with any Debezium connector (MySQL, Postgres, SQL Server, etc.)
    """
    
    def __init__(self, strict_mode: bool = True):
        """
        Args:
            strict_mode: If True, raise exceptions on parse errors
        """
        self.strict_mode = strict_mode
    
    def parse(self, raw_event: Dict[str, Any]) -> Optional[CdcEvent]:
        """
        Parse a raw Debezium event into a normalized CdcEvent.
        
        Args:
            raw_event: Raw JSON event from Kafka
            
        Returns:
            CdcEvent or None if parsing fails (in non-strict mode)
        """
        try:
            # Extract payload (Debezium wraps everything in 'payload')
            payload = raw_event.get("payload")
            if not payload:
                # Some configurations might flatten the message, check if op is at root
                if "op" in raw_event:
                    payload = raw_event
                else:
                    raise ValueError("Missing 'payload' in CDC event")
            
            # Extract operation
            op = payload.get("op")
            if not op:
                raise ValueError("Missing 'op' field in CDC event")
            
            try:
                operation = CdcOperation(op)
            except ValueError:
                # Handle unknown operations gracefully
                logger.warning(f"Unknown operation type: {op}")
                if self.strict_mode:
                    raise
                return None
            
            # Extract before/after states
            before = payload.get("before")
            after = payload.get("after")
            
            # Extract source metadata
            source = payload.get("source", {})
            if not source:
                raise ValueError("Missing 'source' metadata in CDC event")
            
            # Extract database and table (field names vary by connector)
            database = self._extract_database(source)
            table = self._extract_table(source)
            timestamp_ms = source.get("ts_ms", 0)
            
            # Extract transaction info (optional)
            transaction = payload.get("transaction")
            
            return CdcEvent(
                operation=operation,
                before=before,
                after=after,
                source=source,
                transaction=transaction,
                database=database,
                table=table,
                timestamp_ms=timestamp_ms,
                raw_event=raw_event
            )
            
        except Exception as e:
            logger.error(f"Failed to parse CDC event: {e}")
            if self.strict_mode:
                raise
            return None
    
    def _extract_database(self, source: Dict[str, Any]) -> str:
        """
        Extract database name from source metadata.
        Handles different connector field names.
        """
        # MySQL/MariaDB uses 'db'
        # PostgreSQL uses 'schema' or 'db'
        # SQL Server uses 'db'
        # MongoDB uses 'db'
        return source.get("db") or source.get("schema") or "unknown"
    
    def _extract_table(self, source: Dict[str, Any]) -> str:
        """
        Extract table/collection name from source metadata.
        Handles different connector field names.
        """
        # MySQL/MariaDB/PostgreSQL/SQL Server use 'table'
        # MongoDB uses 'collection'
        return source.get("table") or source.get("collection") or "unknown"
    
    def parse_batch(self, raw_events: List[Dict[str, Any]]) -> List[CdcEvent]:
        """
        Parse a batch of CDC events.
        
        Args:
            raw_events: List of raw JSON events
            
        Returns:
            List of successfully parsed CdcEvent objects
        """
        parsed_events = []
        for raw_event in raw_events:
            event = self.parse(raw_event)
            if event:
                parsed_events.append(event)
        
        return parsed_events
    
    def filter_operations(
        self, 
        events: List[CdcEvent], 
        operations: List[CdcOperation]
    ) -> List[CdcEvent]:
        """
        Filter events by operation type.
        
        Args:
            events: List of CDC events
            operations: List of operations to keep
            
        Returns:
            Filtered list of events
        """
        return [e for e in events if e.operation in operations]
    
    def filter_tables(
        self, 
        events: List[CdcEvent], 
        tables: List[str]
    ) -> List[CdcEvent]:
        """
        Filter events by table name.
        
        Args:
            events: List of CDC events
            tables: List of table names to keep
            
        Returns:
            Filtered list of events
        """
        return [e for e in events if e.table in tables]
