"""
CDC Streaming Integration Tests
--------------------------------
Tests for the CDC streaming framework components.
"""

import unittest
from unittest.mock import Mock, MagicMock, patch
from core.streaming.cdc_event_parser import CdcEventParser, CdcOperation, CdcEvent
from core.streaming.kafka_cdc_streamer import KafkaCdcStreamer
from core.streaming.stream_orchestrator import StreamOrchestrator
from core.interfaces.job_context import JobContext


class TestCdcEventParser(unittest.TestCase):
    """Test CDC Event Parser"""
    
    def setUp(self):
        self.parser = CdcEventParser(strict_mode=True)
    
    def test_parse_mysql_insert(self):
        """Test parsing MySQL INSERT event"""
        event = {
            "payload": {
                "op": "c",
                "before": None,
                "after": {"id": "1", "name": "Test"},
                "source": {"db": "testdb", "table": "users", "ts_ms": 1000}
            }
        }
        
        parsed = self.parser.parse(event)
        
        self.assertEqual(parsed.operation, CdcOperation.CREATE)
        self.assertEqual(parsed.database, "testdb")
        self.assertEqual(parsed.table, "users")
        self.assertIsNone(parsed.before)
        self.assertIsNotNone(parsed.after)
    
    def test_parse_postgres_update(self):
        """Test parsing PostgreSQL UPDATE event"""
        event = {
            "payload": {
                "op": "u",
                "before": {"id": "1", "name": "Old"},
                "after": {"id": "1", "name": "New"},
                "source": {"schema": "public", "table": "users", "ts_ms": 2000}
            }
        }
        
        parsed = self.parser.parse(event)
        
        self.assertEqual(parsed.operation, CdcOperation.UPDATE)
        self.assertEqual(parsed.database, "public")
        self.assertIsNotNone(parsed.before)
        self.assertIsNotNone(parsed.after)
    
    def test_parse_delete(self):
        """Test parsing DELETE event"""
        event = {
            "payload": {
                "op": "d",
                "before": {"id": "1"},
                "after": None,
                "source": {"db": "testdb", "table": "users", "ts_ms": 3000}
            }
        }
        
        parsed = self.parser.parse(event)
        
        self.assertEqual(parsed.operation, CdcOperation.DELETE)
        self.assertIsNotNone(parsed.before)
        self.assertIsNone(parsed.after)
    
    def test_filter_operations(self):
        """Test filtering by operation type"""
        events = [
            CdcEvent(CdcOperation.CREATE, None, {}, {}, None, "db", "t", 0, {}),
            CdcEvent(CdcOperation.UPDATE, {}, {}, {}, None, "db", "t", 0, {}),
            CdcEvent(CdcOperation.DELETE, {}, None, {}, None, "db", "t", 0, {}),
        ]
        
        filtered = self.parser.filter_operations(events, [CdcOperation.CREATE])
        
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].operation, CdcOperation.CREATE)


class TestKafkaCdcStreamer(unittest.TestCase):
    """Test Kafka CDC Streamer"""
    
    def setUp(self):
        self.config = {
            "kafka": {
                "bootstrap_servers": "localhost:9092",
                "topics": ["test.db.table"],
                "group_id": "test-group"
            },
            "processing": {
                "checkpoint_location": "/tmp/test-checkpoint"
            },
            "output": {
                "mode": "append",
                "format": "console"
            }
        }
        self.streamer = KafkaCdcStreamer(self.config)
    
    def test_validate_source_success(self):
        """Test successful source validation"""
        self.assertTrue(self.streamer.validate_source())
    
    def test_validate_source_missing_servers(self):
        """Test validation failure with missing bootstrap servers"""
        config = {"kafka": {"topics": ["test"]}}
        streamer = KafkaCdcStreamer(config)
        
        self.assertFalse(streamer.validate_source())
    
    def test_validate_source_missing_topics(self):
        """Test validation failure with missing topics"""
        config = {"kafka": {"bootstrap_servers": "localhost:9092"}}
        streamer = KafkaCdcStreamer(config)
        
        self.assertFalse(streamer.validate_source())
    
    def test_get_connection(self):
        """Test get_connection returns stream query"""
        self.assertIsNone(self.streamer.get_connection())


class TestStreamOrchestrator(unittest.TestCase):
    """Test Stream Orchestrator"""
    
    def setUp(self):
        self.config = {
            "domain_id": "test",
            "spark": {
                "log_level": "ERROR"
            },
            "sources": [
                {
                    "name": "test_source",
                    "kafka": {
                        "bootstrap_servers": "localhost:9092",
                        "topics": ["test.topic"]
                    },
                    "processing": {
                        "checkpoint_location": "/tmp/test"
                    },
                    "output": {
                        "format": "console"
                    }
                }
            ]
        }
        self.orchestrator = StreamOrchestrator(config=self.config)
    
    def test_initialization(self):
        """Test orchestrator initialization"""
        self.assertIsNotNone(self.orchestrator.config)
        self.assertEqual(len(self.orchestrator.streamers), 0)
    
    def test_register_sources(self):
        """Test source registration"""
        self.orchestrator.register_sources()
        
        self.assertEqual(len(self.orchestrator.streamers), 1)
        self.assertIn("test_source", self.orchestrator.streamers)
    
    def test_get_stream_status_not_found(self):
        """Test getting status of non-existent stream"""
        status = self.orchestrator.get_stream_status("nonexistent")
        
        self.assertIsNone(status)


if __name__ == "__main__":
    unittest.main()
