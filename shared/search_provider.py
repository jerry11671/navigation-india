"""
Search Provider Abstraction Layer
Supports: PostgreSQL Full-Text Search, Elasticsearch, or others
Easy to swap without changing application code
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
import os


class SearchProvider(ABC):
    """Abstract base class for search providers"""
    
    @abstractmethod
    async def index_document(
        self,
        index: str,
        doc_id: str,
        document: Dict[str, Any]
    ) -> bool:
        """Index a document for searching"""
        pass
    
    @abstractmethod
    async def search(
        self,
        index: str,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Search documents"""
        pass
    
    @abstractmethod
    async def delete_document(self, index: str, doc_id: str) -> bool:
        """Delete a document from index"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if search provider is healthy"""
        pass


class PostgreSQLSearchProvider(SearchProvider):
    """PostgreSQL Full-Text Search implementation"""
    
    def __init__(self, db_pool):
        self.db = db_pool
        self.index_tables = {
            "users": "users",
            "drivers": "drivers", 
            "rides": "rides",
            "vehicles": "vehicles"
        }
    
    async def index_document(
        self,
        index: str,
        doc_id: str,
        document: Dict[str, Any]
    ) -> bool:
        """PostgreSQL auto-indexes via triggers, this is a no-op"""
        return True
    
    async def search(
        self,
        index: str,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Search using PostgreSQL full-text search"""
        
        if index not in self.index_tables:
            return []
        
        table = self.index_tables[index]
        
        try:
            # Build WHERE clause
            where_parts = [f"search_vector @@ plainto_tsquery('english', ${1})"]
            params = [query]
            param_idx = 2
            
            if filters:
                for key, value in filters.items():
                    where_parts.append(f"{key} = ${param_idx}")
                    params.append(value)
                    param_idx += 1
            
            where_clause = " AND ".join(where_parts)
            
            # Search with ranking
            sql = f"""
                SELECT *, ts_rank(search_vector, plainto_tsquery('english', $1)) as rank
                FROM {table}
                WHERE {where_clause}
                ORDER BY rank DESC
                LIMIT {limit} OFFSET {offset}
            """
            
            rows = await self.db.fetch(sql, *params)
            return [dict(row) for row in rows]
            
        except Exception as e:
            print(f"PostgreSQL search failed: {e}")
            return []
    
    async def delete_document(self, index: str, doc_id: str) -> bool:
        """Delete via normal SQL DELETE"""
        if index not in self.index_tables:
            return False
        
        table = self.index_tables[index]
        try:
            await self.db.execute(f"DELETE FROM {table} WHERE id = $1", doc_id)
            return True
        except:
            return False
    
    async def health_check(self) -> bool:
        try:
            await self.db.fetchval("SELECT 1")
            return True
        except:
            return False


class ElasticsearchProvider(SearchProvider):
    """Elasticsearch implementation (if needed later)"""
    
    def __init__(self):
        self.enabled = os.getenv("ELASTICSEARCH_ENABLED", "false").lower() == "true"
        
        if self.enabled:
            try:
                from elasticsearch import AsyncElasticsearch
                self.client = AsyncElasticsearch(
                    hosts=[os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")]
                )
            except Exception as e:
                print(f"Elasticsearch not available: {e}")
                self.enabled = False
    
    async def index_document(
        self,
        index: str,
        doc_id: str,
        document: Dict[str, Any]
    ) -> bool:
        if not self.enabled:
            return False
        
        try:
            await self.client.index(index=index, id=doc_id, document=document)
            return True
        except Exception as e:
            print(f"Elasticsearch indexing failed: {e}")
            return False
    
    async def search(
        self,
        index: str,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        if not self.enabled:
            return []
        
        try:
            body = {
                "query": {
                    "bool": {
                        "must": [{"match": {"_all": query}}]
                    }
                },
                "from": offset,
                "size": limit
            }
            
            if filters:
                body["query"]["bool"]["filter"] = [
                    {"term": {k: v}} for k, v in filters.items()
                ]
            
            result = await self.client.search(index=index, body=body)
            return [hit["_source"] for hit in result["hits"]["hits"]]
        except Exception as e:
            print(f"Elasticsearch search failed: {e}")
            return []
    
    async def delete_document(self, index: str, doc_id: str) -> bool:
        if not self.enabled:
            return False
        
        try:
            await self.client.delete(index=index, id=doc_id)
            return True
        except:
            return False
    
    async def health_check(self) -> bool:
        if not self.enabled:
            return False
        try:
            return await self.client.ping()
        except:
            return False


class SearchProviderFactory:
    """Factory to create search provider based on configuration"""
    
    @staticmethod
    def create(db_pool=None) -> SearchProvider:
        provider_type = os.getenv("SEARCH_PROVIDER", "postgresql")
        
        if provider_type == "postgresql":
            if not db_pool:
                raise ValueError("PostgreSQL provider requires db_pool")
            return PostgreSQLSearchProvider(db_pool)
        elif provider_type == "elasticsearch":
            return ElasticsearchProvider()
        else:
            raise ValueError(f"Unknown search provider: {provider_type}")


search_instance: Optional[SearchProvider] = None


async def get_search_provider(db_pool=None) -> SearchProvider:
    """Get singleton search provider instance"""
    global search_instance
    if search_instance is None:
        search_instance = SearchProviderFactory.create(db_pool)
    return search_instance
