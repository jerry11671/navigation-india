"""
Logging Provider Abstraction Layer
Supports: GCP Cloud Logging, AWS CloudWatch, Azure Monitor, or Local File
Easy to swap providers without changing application code
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum
import json
import logging
import os


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LoggingProvider(ABC):
    """Abstract base class for logging providers"""
    
    @abstractmethod
    async def log(
        self,
        level: LogLevel,
        message: str,
        service: str,
        context: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
        user_id: Optional[int] = None
    ) -> bool:
        """Log a message with structured data"""
        pass
    
    @abstractmethod
    async def search_logs(
        self,
        query: str,
        service: Optional[str] = None,
        level: Optional[LogLevel] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Search logs with filters"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if logging provider is healthy"""
        pass


class GCPCloudLoggingProvider(LoggingProvider):
    """Google Cloud Logging implementation"""
    
    def __init__(self):
        self.enabled = os.getenv("GCP_LOGGING_ENABLED", "true").lower() == "true"
        self.project_id = os.getenv("GCP_PROJECT_ID")
        
        if self.enabled:
            try:
                from google.cloud import logging as gcp_logging
                self.client = gcp_logging.Client(project=self.project_id)
            except Exception as e:
                print(f"GCP Cloud Logging not available: {e}")
                self.enabled = False
    
    async def log(
        self,
        level: LogLevel,
        message: str,
        service: str,
        context: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
        user_id: Optional[int] = None
    ) -> bool:
        if not self.enabled:
            return False
        
        try:
            logger = self.client.logger(f"navigate-{service}")
            
            struct_data = {
                "message": message,
                "service": service,
                "timestamp": datetime.utcnow().isoformat(),
                "context": context or {},
            }
            
            if trace_id:
                struct_data["trace_id"] = trace_id
            if user_id:
                struct_data["user_id"] = user_id
            
            logger.log_struct(struct_data, severity=level.value)
            return True
        except Exception as e:
            print(f"GCP logging failed: {e}")
            return False
    
    async def search_logs(
        self,
        query: str,
        service: Optional[str] = None,
        level: Optional[LogLevel] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        if not self.enabled:
            return []
        
        filter_parts = [f'textPayload:"{query}"']
        if service:
            filter_parts.append(f'resource.labels.service="{service}"')
        if level:
            filter_parts.append(f'severity="{level.value}"')
        
        filter_str = " AND ".join(filter_parts)
        
        try:
            entries = self.client.list_entries(filter_=filter_str, max_results=limit)
            return [
                {
                    "timestamp": entry.timestamp.isoformat(),
                    "message": entry.payload,
                    "severity": entry.severity
                }
                for entry in entries
            ]
        except Exception as e:
            print(f"GCP search failed: {e}")
            return []
    
    async def health_check(self) -> bool:
        return self.enabled and self.client is not None


class PostgreSQLLoggingProvider(LoggingProvider):
    """PostgreSQL-based logging (fallback or primary)"""
    
    def __init__(self, db_pool):
        self.db = db_pool
        self.enabled = True
    
    async def log(
        self,
        level: LogLevel,
        message: str,
        service: str,
        context: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
        user_id: Optional[int] = None
    ) -> bool:
        try:
            await self.db.execute("""
                INSERT INTO application_logs (
                    level, message, service, context, 
                    trace_id, user_id, timestamp
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, level.value, message, service, json.dumps(context or {}),
                trace_id, user_id, datetime.utcnow())
            return True
        except Exception as e:
            print(f"PostgreSQL logging failed: {e}")
            return False
    
    async def search_logs(
        self,
        query: str,
        service: Optional[str] = None,
        level: Optional[LogLevel] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        conditions = ["message ILIKE $1"]
        params = [f"%{query}%"]
        param_count = 1
        
        if service:
            param_count += 1
            conditions.append(f"service = ${param_count}")
            params.append(service)
        
        if level:
            param_count += 1
            conditions.append(f"level = ${param_count}")
            params.append(level.value)
        
        if start_time:
            param_count += 1
            conditions.append(f"timestamp >= ${param_count}")
            params.append(start_time)
        
        if end_time:
            param_count += 1
            conditions.append(f"timestamp <= ${param_count}")
            params.append(end_time)
        
        where_clause = " AND ".join(conditions)
        
        try:
            rows = await self.db.fetch(f"""
                SELECT level, message, service, context, trace_id, user_id, timestamp
                FROM application_logs
                WHERE {where_clause}
                ORDER BY timestamp DESC
                LIMIT {limit}
            """, *params)
            
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"PostgreSQL search failed: {e}")
            return []
    
    async def health_check(self) -> bool:
        try:
            await self.db.fetchval("SELECT 1")
            return True
        except:
            return False


class LocalFileLoggingProvider(LoggingProvider):
    """Local file logging (development/testing)"""
    
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        self.enabled = True
    
    async def log(
        self,
        level: LogLevel,
        message: str,
        service: str,
        context: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
        user_id: Optional[int] = None
    ) -> bool:
        try:
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "level": level.value,
                "service": service,
                "message": message,
                "context": context,
                "trace_id": trace_id,
                "user_id": user_id
            }
            
            log_file = os.path.join(self.log_dir, f"{service}.log")
            with open(log_file, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
            return True
        except Exception as e:
            print(f"File logging failed: {e}")
            return False
    
    async def search_logs(
        self,
        query: str,
        service: Optional[str] = None,
        level: Optional[LogLevel] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        results = []
        
        if service:
            log_files = [f"{service}.log"]
        else:
            log_files = [f for f in os.listdir(self.log_dir) if f.endswith(".log")]
        
        for log_file in log_files:
            try:
                with open(os.path.join(self.log_dir, log_file), "r") as f:
                    for line in f:
                        entry = json.loads(line.strip())
                        
                        if query.lower() not in entry.get("message", "").lower():
                            continue
                        if level and entry.get("level") != level.value:
                            continue
                        
                        results.append(entry)
                        if len(results) >= limit:
                            return results
            except Exception:
                continue
        
        return results
    
    async def health_check(self) -> bool:
        return os.path.isdir(self.log_dir)


class MultiLoggingProvider(LoggingProvider):
    """Write to multiple providers simultaneously (redundancy)"""
    
    def __init__(self, providers: List[LoggingProvider]):
        self.providers = providers
    
    async def log(
        self,
        level: LogLevel,
        message: str,
        service: str,
        context: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
        user_id: Optional[int] = None
    ) -> bool:
        results = []
        for provider in self.providers:
            try:
                result = await provider.log(level, message, service, context, trace_id, user_id)
                results.append(result)
            except Exception as e:
                print(f"Provider failed: {e}")
                results.append(False)
        
        return any(results)
    
    async def search_logs(
        self,
        query: str,
        service: Optional[str] = None,
        level: Optional[LogLevel] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        for provider in self.providers:
            try:
                results = await provider.search_logs(query, service, level, start_time, end_time, limit)
                if results:
                    return results
            except Exception:
                continue
        return []
    
    async def health_check(self) -> bool:
        return any([await p.health_check() for p in self.providers])


class LoggerFactory:
    """Factory to create logging provider based on configuration"""
    
    @staticmethod
    def create(db_pool=None) -> LoggingProvider:
        provider_type = os.getenv("LOGGING_PROVIDER", "gcp")
        
        if provider_type == "gcp":
            return GCPCloudLoggingProvider()
        elif provider_type == "postgresql":
            if not db_pool:
                raise ValueError("PostgreSQL provider requires db_pool")
            return PostgreSQLLoggingProvider(db_pool)
        elif provider_type == "local":
            return LocalFileLoggingProvider()
        elif provider_type == "multi":
            providers = []
            if os.getenv("GCP_LOGGING_ENABLED", "false").lower() == "true":
                providers.append(GCPCloudLoggingProvider())
            if db_pool:
                providers.append(PostgreSQLLoggingProvider(db_pool))
            providers.append(LocalFileLoggingProvider())
            return MultiLoggingProvider(providers)
        else:
            raise ValueError(f"Unknown logging provider: {provider_type}")


logger_instance: Optional[LoggingProvider] = None


async def get_logger(db_pool=None) -> LoggingProvider:
    """Get singleton logger instance"""
    global logger_instance
    if logger_instance is None:
        logger_instance = LoggerFactory.create(db_pool)
    return logger_instance
