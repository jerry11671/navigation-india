"""
Cloudflare R2 Storage Adapter
S3-compatible object storage at 100x lower cost

Cost: ₹0.015 per GB/month (vs ₹1.50 for S3)
"""

import boto3
from botocore.config import Config
from typing import Optional


class CloudflareR2Adapter:
    """
    Cloudflare R2 storage adapter (S3-compatible)
    
    Benefits:
    - 100x cheaper than S3
    - Zero egress fees
    - S3-compatible API
    - Global edge network
    
    Setup:
    1. Create R2 bucket at Cloudflare dashboard
    2. Generate API token
    3. Configure endpoint
    """

    def __init__(
        self,
        account_id: str,
        access_key_id: str,
        secret_access_key: str,
        bucket_name: str,
    ):
        """
        Initialize R2 client
        
        Args:
            account_id: Cloudflare account ID
            access_key_id: R2 access key
            secret_access_key: R2 secret key
            bucket_name: R2 bucket name
        """
        # R2 endpoint format
        endpoint_url = f"https://{account_id}.r2.cloudflarestorage.com"
        
        # S3-compatible client
        self.s3_client = boto3.client(
            's3',
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            config=Config(signature_version='s3v4'),
            region_name='auto',
        )
        
        self.bucket_name = bucket_name

    async def upload_invoice(
        self,
        invoice_id: str,
        pdf_bytes: bytes,
        metadata: Optional[dict] = None,
    ) -> str:
        """
        Upload invoice PDF to R2
        
        Returns: Public URL
        """
        key = f"invoices/{invoice_id}.pdf"
        
        # Upload with metadata
        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=pdf_bytes,
            ContentType='application/pdf',
            Metadata=metadata or {},
            ServerSideEncryption='AES256',  # Encrypt at rest
        )
        
        # Generate public URL
        url = f"https://pub-{self.bucket_name}.r2.dev/{key}"
        
        print(f"✅ Uploaded invoice {invoice_id} to R2")
        return url

    async def get_invoice(self, invoice_id: str) -> Optional[bytes]:
        """Retrieve invoice from R2"""
        key = f"invoices/{invoice_id}.pdf"
        
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=key,
            )
            
            return response['Body'].read()
            
        except Exception as e:
            print(f"❌ Failed to retrieve invoice {invoice_id}: {e}")
            return None

    async def delete_invoice(self, invoice_id: str) -> bool:
        """Delete invoice from R2"""
        key = f"invoices/{invoice_id}.pdf"
        
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=key,
            )
            return True
        except Exception as e:
            print(f"❌ Failed to delete invoice {invoice_id}: {e}")
            return False

    async def generate_presigned_url(
        self,
        invoice_id: str,
        expiration: int = 3600,
    ) -> str:
        """
        Generate temporary download URL
        
        Args:
            expiration: URL validity in seconds (default 1 hour)
        
        Returns: Presigned URL
        """
        key = f"invoices/{invoice_id}.pdf"
        
        url = self.s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': self.bucket_name, 'Key': key},
            ExpiresIn=expiration,
        )
        
        return url
