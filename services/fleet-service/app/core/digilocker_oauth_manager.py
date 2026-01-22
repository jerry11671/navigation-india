import asyncio
import httpx
from typing import Dict, Optional, List
from datetime import datetime, timedelta
import logging
import os
import hashlib
import secrets

logger = logging.getLogger(__name__)


class DigiLockerOAuthManager:
    """
    2100-level autonomous DigiLocker OAuth integration.
    Handles user consent, document fetching, and real-time expiry monitoring.
    """
    
    def __init__(self):
        self.api_url = os.getenv("DIGILOCKER_API_URL", "https://api.digilocker.gov.in")
        self.client_id = os.getenv("DIGILOCKER_CLIENT_ID", "")
        self.client_secret = os.getenv("DIGILOCKER_CLIENT_SECRET", "")
        self.redirect_uri = os.getenv("DIGILOCKER_REDIRECT_URI", "http://localhost:8050/callback/digilocker")
        
        # OAuth state management
        self.pending_auth: Dict[str, Dict] = {}
    
    async def initiate_oauth_flow(self, user_id: int, vehicle_id: int) -> Dict:
        """
        Initiate OAuth flow for user to grant DigiLocker access.
        Returns authorization URL for user to visit.
        """
        state = secrets.token_urlsafe(32)
        
        # Store pending authorization
        self.pending_auth[state] = {
            'user_id': user_id,
            'vehicle_id': vehicle_id,
            'initiated_at': datetime.utcnow(),
            'expires_at': datetime.utcnow() + timedelta(minutes=15)
        }
        
        # Build authorization URL
        auth_url = (
            f"{self.api_url}/public/oauth2/1/authorize"
            f"?response_type=code"
            f"&client_id={self.client_id}"
            f"&redirect_uri={self.redirect_uri}"
            f"&state={state}"
            f"&scope=RC+FITNESS+INSURANCE"
        )
        
        return {
            'authorization_url': auth_url,
            'state': state,
            'expires_in': 900
        }
    
    async def handle_oauth_callback(
        self,
        code: str,
        state: str
    ) -> Dict:
        """
        Handle OAuth callback after user authorization.
        Exchange code for access token.
        """
        # Validate state
        if state not in self.pending_auth:
            raise ValueError("Invalid or expired OAuth state")
        
        auth_data = self.pending_auth.pop(state)
        
        if datetime.utcnow() > auth_data['expires_at']:
            raise ValueError("OAuth session expired")
        
        # Exchange code for token
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_url}/public/oauth2/1/token",
                    data={
                        'grant_type': 'authorization_code',
                        'code': code,
                        'client_id': self.client_id,
                        'client_secret': self.client_secret,
                        'redirect_uri': self.redirect_uri
                    },
                    timeout=15.0
                )
                
                if response.status_code != 200:
                    raise Exception(f"Token exchange failed: {response.text}")
                
                token_data = response.json()
                
                return {
                    'user_id': auth_data['user_id'],
                    'vehicle_id': auth_data['vehicle_id'],
                    'access_token': token_data.get('access_token'),
                    'refresh_token': token_data.get('refresh_token'),
                    'expires_in': token_data.get('expires_in', 3600),
                    'token_type': token_data.get('token_type', 'Bearer')
                }
                
        except Exception as e:
            logger.error(f"OAuth callback error: {e}")
            raise
    
    async def fetch_document_autonomous(
        self,
        access_token: str,
        doc_type: str,
        vehicle_reg: str
    ) -> Dict:
        """
        Autonomously fetch document from DigiLocker.
        doc_type: RC, FITNESS, or INSURANCE
        """
        try:
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            async with httpx.AsyncClient() as client:
                # Get list of documents
                response = await client.get(
                    f"{self.api_url}/public/api/1.0/issued-docs",
                    headers=headers,
                    timeout=15.0
                )
                
                if response.status_code != 200:
                    raise Exception(f"Failed to fetch documents: {response.text}")
                
                docs = response.json()
                
                # Find matching document
                matching_doc = None
                for doc in docs.get('items', []):
                    if doc_type in doc.get('doctype', '').upper():
                        if vehicle_reg in doc.get('name', ''):
                            matching_doc = doc
                            break
                
                if not matching_doc:
                    return {
                        'success': False,
                        'error': f'No {doc_type} document found for {vehicle_reg}'
                    }
                
                # Fetch document details
                doc_uri = matching_doc.get('uri')
                doc_response = await client.get(
                    f"{self.api_url}/public/api/1.0/issued-docs/{doc_uri}",
                    headers=headers,
                    timeout=15.0
                )
                
                if doc_response.status_code != 200:
                    raise Exception(f"Failed to fetch document details: {doc_response.text}")
                
                doc_details = doc_response.json()
                
                # Extract metadata
                metadata = self._extract_document_metadata(doc_details, doc_type)
                
                return {
                    'success': True,
                    'doc_type': doc_type,
                    'doc_uri': doc_uri,
                    'metadata': metadata,
                    'verified_at': datetime.utcnow().isoformat(),
                    'digilocker_verified': True
                }
                
        except Exception as e:
            logger.error(f"Document fetch error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _extract_document_metadata(self, doc_data: Dict, doc_type: str) -> Dict:
        """Extract and normalize document metadata"""
        metadata = {
            'document_number': doc_data.get('docnum', ''),
            'issue_date': doc_data.get('issuedate', ''),
            'issuer': doc_data.get('issuer', ''),
        }
        
        if doc_type == 'RC':
            metadata.update({
                'registration_number': doc_data.get('regno', ''),
                'owner_name': doc_data.get('owner', ''),
                'vehicle_class': doc_data.get('vehclass', ''),
                'fuel_type': doc_data.get('fuel', ''),
                'manufacturer': doc_data.get('maker', ''),
                'model': doc_data.get('model', ''),
                'year': doc_data.get('mfgyear', ''),
            })
        
        elif doc_type == 'FITNESS':
            metadata.update({
                'registration_number': doc_data.get('regno', ''),
                'valid_from': doc_data.get('validfrom', ''),
                'valid_upto': doc_data.get('validupto', ''),
                'certificate_number': doc_data.get('certno', ''),
            })
        
        elif doc_type == 'INSURANCE':
            metadata.update({
                'registration_number': doc_data.get('regno', ''),
                'policy_number': doc_data.get('policyno', ''),
                'insurer': doc_data.get('insurer', ''),
                'valid_from': doc_data.get('validfrom', ''),
                'valid_upto': doc_data.get('validupto', ''),
                'cover_type': doc_data.get('covertype', 'COMPREHENSIVE'),
            })
        
        return metadata
    
    async def monitor_document_expiry(self):
        """
        Autonomous background worker to monitor document expiry.
        Sends alerts 30 days before expiry.
        """
        while True:
            try:
                logger.info("Running document expiry check...")
                
                # TODO: Query database for vehicles with expiring documents
                # Send notifications 30 days before expiry
                
                await asyncio.sleep(86400)  # Run daily
                
            except Exception as e:
                logger.error(f"Expiry monitor error: {e}")
                await asyncio.sleep(3600)
    
    async def refresh_access_token(self, refresh_token: str) -> Dict:
        """Refresh expired access token"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_url}/public/oauth2/1/token",
                    data={
                        'grant_type': 'refresh_token',
                        'refresh_token': refresh_token,
                        'client_id': self.client_id,
                        'client_secret': self.client_secret
                    },
                    timeout=15.0
                )
                
                if response.status_code != 200:
                    raise Exception(f"Token refresh failed: {response.text}")
                
                return response.json()
                
        except Exception as e:
            logger.error(f"Token refresh error: {e}")
            raise
    
    async def validate_all_vehicle_documents(
        self,
        access_token: str,
        vehicle_reg: str
    ) -> Dict:
        """
        Validate all required documents for a vehicle.
        Returns comprehensive validation status.
        """
        results = {
            'vehicle_registration': vehicle_reg,
            'validation_timestamp': datetime.utcnow().isoformat(),
            'documents': {}
        }
        
        # Fetch all document types
        for doc_type in ['RC', 'FITNESS', 'INSURANCE']:
            doc_result = await self.fetch_document_autonomous(
                access_token, doc_type, vehicle_reg
            )
            results['documents'][doc_type] = doc_result
        
        # Determine overall status
        all_valid = all(
            doc.get('success', False) 
            for doc in results['documents'].values()
        )
        
        results['overall_status'] = 'VALID' if all_valid else 'INVALID'
        results['is_gold_premium_eligible'] = all_valid
        
        return results


# Singleton instance
digilocker_oauth = DigiLockerOAuthManager()
