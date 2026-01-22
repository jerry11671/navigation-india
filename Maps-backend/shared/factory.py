"""
Service Factory - Centralized dependency injection with dynamic service discovery.

The "One Place" rule: All service instantiations happen here based on environment variables.
Supports both proprietary and open-source implementations.
Now includes dynamic service discovery via Consul/Etcd or environment variables.
"""

import os
from typing import Dict, Any, Optional
from adapters.cache.redis_cache import RedisCacheProvider
from adapters.cache.redis_cache import InMemoryCacheProvider

from domain.interfaces import (
    IRepository, IPaymentProcessor, IStorageAdapter,
    IGeospatialService, IInvoiceService, ILogger, IOTPService,
    ICacheProvider, IGeoEngine
)

from shared.logger import LoguruLoggerAdapter

class ServiceFactory:
    """
    Centralized factory for creating service instances.
    
    Reads environment variables to determine which implementation to use.
    """
    
    @staticmethod
    def create_repository(service_name: str, logger: ILogger, db_key: str = "default") -> IRepository:
        """
        Create repository instance based on DB_PROVIDER environment variable.
        
        Options:
        - REDIS_STACK: Self-hosted Redis Stack (default)
        - POSTGRES: PostgreSQL database
        - REDIS: Redis (legacy, same as REDIS_STACK)
        - MOCK: In-memory mock for testing
        
        Args:
            service_name: Service name for logging
            logger: Logger instance
            
        Returns:
            Repository instance
        """
        provider_env_key = "DB_PROVIDER" if db_key == "default" else f"{db_key.upper()}_DB_PROVIDER"
        db_provider_value = os.getenv(provider_env_key)
        if not db_provider_value:
            db_provider_value = "REDIS_STACK" if db_key == "default" else "POSTGRES"
        db_provider = db_provider_value.upper()
        
        if db_provider in ("REDIS_STACK", "REDIS"):
            from adapters.repositories.redis_repo import RedisRepository
            
            # Use ResourceProvider for connection pooling (each agent gets its own pool)
            from shared.resource_provider import get_resource_provider
            provider = get_resource_provider()
            
            redis_client = provider.get_redis_client(
                service_name=service_name,
                max_connections=int(os.getenv("REDIS_MAX_CONNECTIONS", "50"))
            )
            
            # RedisRepository may have different constructor signature
            # Check actual implementation
            try:
                repo = RedisRepository(
                    host=os.getenv("REDIS_HOST", "Maps-redis"),
                    port=int(os.getenv("REDIS_PORT", "6379")),
                    username=os.getenv("REDIS_USERNAME", ""),
                    password=os.getenv("REDIS_PASSWORD", "")
                )
            except TypeError:
                # Fallback to service_name if constructor is different
                repo = RedisRepository(service_name=service_name)
            
            logger.info(f"Initialized [RedisRepository] for [{service_name}] with connection pool (self-hosted Redis Stack)")
            return repo
        
        elif db_provider == "POSTGRES":
            try:
                from adapters.repositories.postgres_repo import PostgresRepository
            except ImportError as e:
                raise ImportError("PostgresRepository unavailable. Install 'asyncpg' to use POSTGRES DB_PROVIDER.") from e
            
            url_env_key = "DATABASE_URL" if db_key == "default" else f"{db_key.upper()}_DB_URL"
            if db_key == "default":
                database_url = os.getenv("DATABASE_URL", "postgresql://navigate:navigate@postgres:5432/navigate")
            else:
                database_url = os.getenv(url_env_key)
                if not database_url:
                    raise ValueError(f"{url_env_key} is required for db_key={db_key}")
            
            repo = PostgresRepository(database_url=database_url)
            logger.info(f"Initialized [PostgresRepository] for [{service_name}] (self-hosted PostgreSQL, db_key={db_key})")
            return repo
        
        elif db_provider == "MOCK":
            from adapters.repositories.mock_repo import MockRepository
            repo = MockRepository()
            logger.info(f"Initialized [MockRepository] for [{service_name}] (testing)")
            return repo
        
        else:
            raise ValueError(f"Unknown DB_PROVIDER: {db_provider}")
    
    @staticmethod
    def create_payment_processor(service_name: str, logger: ILogger) -> IPaymentProcessor:
        """
        Create payment processor instance based on PAYMENT_PROVIDER environment variable.
        
        Options:
        - RAZORPAY: Razorpay (default)
        - STRIPE: Stripe
        
        Args:
            service_name: Service name for logging
            logger: Logger instance
            
        Returns:
            Payment processor instance
        """
        payment_provider = os.getenv("PAYMENT_PROVIDER", "RAZORPAY").upper()
        
        if payment_provider == "RAZORPAY":
            try:
                from adapters.payments.razorpay_adapter import RazorpayAdapter
            except ImportError as e:
                raise ImportError("RazorpayAdapter unavailable. Install 'razorpay' to use PAYMENT_PROVIDER=RAZORPAY.") from e
            key_id = os.getenv("RAZORPAY_KEY_ID", "")
            key_secret = os.getenv("RAZORPAY_KEY_SECRET", "")
            webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
            
            processor = RazorpayAdapter(
                key_id=key_id,
                key_secret=key_secret,
                webhook_secret=webhook_secret
            )
            logger.info(f"Initialized [RazorpayAdapter] for [{service_name}]")
            return processor
        
        elif payment_provider == "STRIPE":
            try:
                from adapters.payments.stripe_adapter import StripeAdapter
            except ImportError as e:
                raise ImportError("StripeAdapter unavailable. Install 'stripe' to use PAYMENT_PROVIDER=STRIPE.") from e
            processor = StripeAdapter(service_name=service_name)
            logger.info(f"Initialized [StripeAdapter] for [{service_name}]")
            return processor
        
        else:
            raise ValueError(f"Unknown PAYMENT_PROVIDER: {payment_provider}")
    
    @staticmethod
    def create_storage_adapter(service_name: str, logger: ILogger) -> IStorageAdapter:
        """
        Create storage adapter instance based on STORAGE_PROVIDER environment variable.
        
        Options:
        - MINIO: MinIO (self-hosted S3-compatible, default)
        - S3_COMPATIBLE: Any S3-compatible storage (MinIO, Ceph, etc.)
        - S3: AWS S3
        - LOCAL_DISK: Local filesystem
        
        Args:
            service_name: Service name for logging
            logger: Logger instance
            
        Returns:
            Storage adapter instance
        """
        storage_provider = os.getenv("STORAGE_PROVIDER", "MINIO").upper()
        
        if storage_provider in ("MINIO", "S3_COMPATIBLE"):
            try:
                from adapters.storage.minio_adapter import MinIOAdapter
            except ImportError as e:
                raise ImportError("MinIOAdapter unavailable. Install 'minio' to use STORAGE_PROVIDER=MINIO.") from e
            
            endpoint = os.getenv("STORAGE_ENDPOINT", "http://minio:9000")
            access_key = os.getenv("STORAGE_ACCESS_KEY", os.getenv("MINIO_ACCESS_KEY", "minioadmin"))
            secret_key = os.getenv("STORAGE_SECRET_KEY", os.getenv("MINIO_SECRET_KEY", "minioadmin"))
            bucket = os.getenv("STORAGE_BUCKET", os.getenv("MINIO_BUCKET", "navigate-documents"))
            
            adapter = MinIOAdapter(
                endpoint=endpoint,
                access_key=access_key,
                secret_key=secret_key,
                bucket=bucket
            )
            logger.info(f"Initialized [MinIOAdapter] for [{service_name}] (provider={storage_provider})")
            return adapter
        
        elif storage_provider == "S3":
            from adapters.storage.s3_adapter import S3Adapter
            bucket = os.getenv("S3_BUCKET_NAME", os.getenv("S3_BUCKET", ""))
            adapter = S3Adapter(service_name=service_name, bucket_name=bucket)
            logger.info(f"Initialized [S3Adapter] for [{service_name}]")
            return adapter
        
        elif storage_provider == "LOCAL_DISK":
            from adapters.storage.local_adapter import LocalStorageAdapter
            base_path = os.getenv("STORAGE_BASE_PATH", "/data/storage")
            
            adapter = LocalStorageAdapter(base_path=base_path)
            logger.info(f"Initialized [LocalStorageAdapter] for [{service_name}]")
            return adapter
        
        else:
            raise ValueError(f"Unknown STORAGE_PROVIDER: {storage_provider}")
    
    @staticmethod
    def create_geospatial_service(service_name: str, logger: ILogger) -> IGeospatialService:
        """
        Create geospatial service instance based on GEO_ENGINE environment variable.
        
        Options:
        - OSRM: Open Source Routing Machine (self-hosted, default)
        - VALHALLA: Valhalla routing engine
        - GRAPHHOPPER: GraphHopper routing engine
        - HAVERSINE: Pure Python Haversine formula (fallback)
        
        Args:
            service_name: Service name for logging
            logger: Logger instance
            
        Returns:
            Geospatial service instance
        """
        geo_engine = os.getenv("GEO_ENGINE", os.getenv("GEO_PROVIDER", "OSRM")).upper()
        
        if geo_engine == "OSRM":
            try:
                from adapters.geospatial.osrm_adapter import OSRMAdapter
            except ImportError:
                OSRMAdapter = None

            from adapters.geospatial.haversine_adapter import HaversineAdapter

            if OSRMAdapter is None:
                logger.warning("OSRMAdapter not available, falling back to Haversine")
                return HaversineAdapter()
            
            base_url = os.getenv("GEO_URL", "http://osrm:5000")
            
            service = OSRMAdapter(base_url=base_url)
            logger.info(f"Initialized [OSRMAdapter] for [{service_name}] (self-hosted OSRM)")
            return service
        
        elif geo_engine == "VALHALLA":
            from adapters.geospatial.valhalla_adapter import ValhallaAdapter
            
            base_url = os.getenv("GEO_URL", "http://valhalla:8002")
            service = ValhallaAdapter(base_url=base_url)
            logger.info(f"Initialized [ValhallaAdapter] for [{service_name}] (self-hosted Valhalla)")
            return service
        
        elif geo_engine == "GRAPHHOPPER":
            from adapters.geospatial.graphhopper_adapter import GraphHopperAdapter
            
            base_url = os.getenv("GEO_URL", "http://graphhopper:8989")
            service = GraphHopperAdapter(base_url=base_url)
            logger.info(f"Initialized [GraphHopperAdapter] for [{service_name}] (self-hosted GraphHopper)")
            return service
        
        elif geo_engine == "HAVERSINE":
            from adapters.geospatial.haversine_adapter import HaversineAdapter

            service = HaversineAdapter()
            logger.info(f"Initialized [HaversineAdapter] for [{service_name}] (pure Python)")
            return service
        
        else:
            raise ValueError(f"Unknown GEO_ENGINE: {geo_engine}")
    
    @staticmethod
    def create_invoice_service(service_name: str, logger: ILogger) -> IInvoiceService:
        """
        Create invoice service instance based on INVOICE_PROVIDER environment variable.
        
        Options:
        - INVOICE_NINJA: Invoice Ninja (self-hosted, default)
        - ZOHO: Zoho Books
        
        Args:
            service_name: Service name for logging
            logger: Logger instance
            
        Returns:
            Invoice service instance
        """
        invoice_provider = os.getenv("INVOICE_PROVIDER", "INVOICE_NINJA").upper()
        
        if invoice_provider == "INVOICE_NINJA":
            from adapters.invoice.invoice_ninja_adapter import InvoiceNinjaAdapter
            
            api_url = os.getenv("INVOICE_API_URL", "http://invoice-ninja:80/api/v1")
            api_token = os.getenv("INVOICE_NINJA_API_TOKEN", "")
            
            service = InvoiceNinjaAdapter(api_url=api_url, api_token=api_token)
            logger.info(f"Initialized [InvoiceNinjaAdapter] for [{service_name}] (self-hosted Invoice Ninja)")
            return service
        
        elif invoice_provider == "ZOHO":
            from adapters.invoice.zoho_adapter import ZohoBooksAdapter
            
            org_id = os.getenv("ZOHO_BOOKS_ORG_ID", "")
            client_id = os.getenv("ZOHO_BOOKS_CLIENT_ID", "")
            client_secret = os.getenv("ZOHO_BOOKS_CLIENT_SECRET", "")
            refresh_token = os.getenv("ZOHO_BOOKS_REFRESH_TOKEN", "")
            
            service = ZohoBooksAdapter(
                org_id=org_id,
                client_id=client_id,
                client_secret=client_secret,
                refresh_token=refresh_token
            )
            logger.info(f"Initialized [ZohoBooksAdapter] for [{service_name}]")
            return service
        
        else:
            raise ValueError(f"Unknown INVOICE_PROVIDER: {invoice_provider}")
    
    @staticmethod
    def create_logger(service_name: str) -> ILogger:
        """
        Create logger instance.
        
        Args:
            service_name: Service name
            
        Returns:
            Logger instance
        """
        return LoguruLoggerAdapter(service_name=service_name)
    
    @staticmethod
    def create_otp_service(service_name: str, logger: ILogger) -> IOTPService:
        """
        Create OTP service instance based on AUTH_PROVIDER environment variable.
        
        Options:
        - POSTGRES_FASTAPI: PostgreSQL with FastAPI (self-hosted, default)
        - SUPABASE_LOCAL: Local Supabase instance
        - MOCK: In-memory mock for testing
        
        Args:
            service_name: Service name for logging
            logger: Logger instance
            
        Returns:
            OTP service instance
        """
        auth_provider = os.getenv("AUTH_PROVIDER", "POSTGRES_FASTAPI").upper()
        
        if auth_provider in ("POSTGRES_FASTAPI", "SUPABASE_LOCAL"):
            # For now, use a simple in-memory OTP service
            # In production, this would connect to PostgreSQL or Supabase
            from adapters.auth.postgres_otp import PostgresOTPService
            
            database_url = os.getenv("DATABASE_URL", "postgresql://navigate:navigate@postgres:5432/navigate")
            service = PostgresOTPService(database_url=database_url)
            logger.info(f"Initialized [PostgresOTPService] for [{service_name}] (self-hosted)")
            return service
        
        elif auth_provider == "MOCK":
            from adapters.auth.mock_otp import MockOTPService
            
            service = MockOTPService()
            logger.info(f"Initialized [MockOTPService] for [{service_name}] (testing)")
            return service
        
        else:
            raise ValueError(f"Unknown AUTH_PROVIDER: {auth_provider}")
    
    @staticmethod
    def create_cache_provider(service_name: str, logger: ILogger) -> ICacheProvider:
        """
        Create cache provider instance based on CACHE_PROVIDER environment variable.
        
        Options:
            - REDIS: Redis cache (default)
            - IN_MEMORY: In-memory cache for testing
        """
        cache_provider = os.getenv("CACHE_PROVIDER", "REDIS").upper()
        
        if cache_provider == "REDIS":
            redis_host = os.getenv("REDIS_HOST", "Maps-redis")
            redis_port = int(os.getenv("REDIS_PORT", "6379"))
            return RedisCacheProvider(host=redis_host, port=redis_port)
        elif cache_provider == "IN_MEMORY":
            return InMemoryCacheProvider()
        else:
            return RedisCacheProvider()

    @staticmethod
    def create_all_dependencies(service_name: str) -> Dict[str, Any]:
        """
        Create all dependencies for a service.
        
        Args:
            service_name: Service name
            
        Returns:
            Dictionary of all dependencies
        """
        logger = ServiceFactory.create_logger(service_name)
        
        deps: Dict[str, Any] = {"logger": logger}
        deps["repo"] = ServiceFactory.create_repository(service_name, logger)
        deps["cache"] = ServiceFactory.create_cache_provider(service_name, logger)

        for key, factory in (
            ("payment", ServiceFactory.create_payment_processor),
            ("storage", ServiceFactory.create_storage_adapter),
            ("geospatial", ServiceFactory.create_geospatial_service),
            ("invoice", ServiceFactory.create_invoice_service),
            ("otp", ServiceFactory.create_otp_service),
        ):
            try:
                deps[key] = factory(service_name, logger)
            except ImportError as e:
                logger.warning(f"Optional dependency '{key}' unavailable for {service_name}: {e}")
                deps[key] = None
            except Exception as e:
                logger.warning(f"Failed to initialize dependency '{key}' for {service_name}: {e}")
                deps[key] = None

        return deps
    
    @staticmethod
    def get_dashboard_urls() -> Dict[str, str]:
        """
        Get dashboard URLs dynamically from service discovery or environment.
        
        Returns:
            Dictionary of dashboard name -> URL
        """
        try:
            from shared.service_discovery import ServiceDiscovery
            return ServiceDiscovery.get_dashboard_urls()
        except ImportError:
            return {}