"""
Email Service - Zoho SMTP Integration
Professional email sending for OTPs, invoices, and notifications
"""
from fastapi import BackgroundTasks
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from pydantic import EmailStr, BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
import os
from .config import get_config

config = get_config()

# Zoho SMTP Configuration
email_conf = ConnectionConfig(
    MAIL_USERNAME=config.MAIL_USERNAME or "support@navigate-india.com",
    MAIL_PASSWORD=config.MAIL_PASSWORD or "",
    MAIL_FROM=config.MAIL_USERNAME or "support@navigate-india.com",
    MAIL_PORT=config.MAIL_PORT,
    MAIL_SERVER=config.MAIL_SERVER,
    MAIL_FROM_NAME=config.MAIL_FROM_NAME,
    MAIL_STARTTLS=config.MAIL_USE_TLS,
    MAIL_SSL_TLS=config.MAIL_USE_SSL,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

fast_mail = FastMail(email_conf)


# ============================================================================
# EMAIL MODELS
# ============================================================================

class EmailTemplate(BaseModel):
    """Base email template"""
    subject: str
    body: str
    recipient: EmailStr
    cc: Optional[List[EmailStr]] = None
    bcc: Optional[List[EmailStr]] = None


# ============================================================================
# CORE EMAIL FUNCTION
# ============================================================================

async def send_email(
    to_email: str,
    subject: str,
    body: str,
    html_body: Optional[str] = None,
    cc: Optional[List[str]] = None,
    bcc: Optional[List[str]] = None,
    from_email: Optional[str] = None
) -> Dict[str, Any]:
    """
    Send email via Zoho SMTP
    
    Args:
        to_email: Recipient email address
        subject: Email subject
        body: Plain text body
        html_body: HTML body (optional, will use body if not provided)
        cc: CC recipients
        bcc: BCC recipients
        from_email: Custom from address (default: support@navigate-india.com)
    
    Returns:
        Dict with success status and message
    """
    try:
        # Use support email as default sender
        sender = from_email or config.SUPPORT_EMAIL
        
        # Never allow sending from admin@ (per user requirement)
        if sender == "admin@navigate-india.com":
            sender = config.SUPPORT_EMAIL
        
        # Create message
        message = MessageSchema(
            subject=subject,
            recipients=[to_email],
            body=html_body or body,
            subtype=MessageType.html if html_body else MessageType.plain,
            cc=cc or [],
            bcc=bcc or []
        )
        
        # Send email
        await fast_mail.send_message(message)
        
        return {
            "success": True,
            "message": f"Email sent successfully to {to_email}",
            "sent_at": datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to send email: {str(e)}",
            "error": str(e)
        }


# ============================================================================
# EMAIL TEMPLATES
# ============================================================================

async def send_otp_email(to_email: str, otp: str, expires_in_minutes: int = 5) -> Dict:
    """Send OTP email"""
    subject = "Your Navigate India OTP Code"
    
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
            .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
            .otp-box {{ background: white; padding: 20px; text-align: center; font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #667eea; border: 2px dashed #667eea; border-radius: 8px; margin: 20px 0; }}
            .footer {{ text-align: center; margin-top: 20px; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🚗 Navigate India</h1>
                <p>Your Trusted Ride Partner</p>
            </div>
            <div class="content">
                <h2>OTP Verification</h2>
                <p>Your One-Time Password for login/verification:</p>
                <div class="otp-box">{otp}</div>
                <p><strong>⏰ Valid for {expires_in_minutes} minutes</strong></p>
                <p>If you didn't request this OTP, please ignore this email or contact our support team.</p>
                <p><strong>Security Tip:</strong> Never share your OTP with anyone, including Navigate staff.</p>
            </div>
            <div class="footer">
                <p>© 2024 Navigate India. All rights reserved.</p>
                <p>Need help? Email us at <a href="mailto:support@navigate-india.com">support@navigate-india.com</a></p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return await send_email(to_email, subject, f"Your OTP is: {otp}", html_body)


async def send_invoice_email(
    to_email: str,
    invoice_data: Dict[str, Any],
    pdf_attachment: Optional[bytes] = None
) -> Dict:
    """Send GST invoice email"""
    subject = f"Invoice #{invoice_data.get('invoice_number')} - Navigate India"
    
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: #667eea; color: white; padding: 30px; text-align: center; }}
            .invoice-details {{ background: #f9f9f9; padding: 20px; margin: 20px 0; }}
            .total {{ font-size: 24px; font-weight: bold; color: #667eea; }}
            table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
            th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }}
            th {{ background: #667eea; color: white; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Navigate India</h1>
                <p>Tax Invoice</p>
            </div>
            <div class="invoice-details">
                <p><strong>Invoice Number:</strong> {invoice_data.get('invoice_number')}</p>
                <p><strong>Date:</strong> {invoice_data.get('date')}</p>
                <p><strong>Ride ID:</strong> {invoice_data.get('ride_id')}</p>
                
                <table>
                    <tr>
                        <th>Description</th>
                        <th>Amount</th>
                    </tr>
                    <tr>
                        <td>Base Fare</td>
                        <td>₹{invoice_data.get('base_fare', 0):.2f}</td>
                    </tr>
                    <tr>
                        <td>Distance Fare</td>
                        <td>₹{invoice_data.get('distance_fare', 0):.2f}</td>
                    </tr>
                    <tr>
                        <td>Time Fare</td>
                        <td>₹{invoice_data.get('time_fare', 0):.2f}</td>
                    </tr>
                    <tr>
                        <td>Platform Fee</td>
                        <td>₹{invoice_data.get('platform_fee', 0):.2f}</td>
                    </tr>
                    <tr>
                        <td>CGST ({invoice_data.get('cgst_rate', 9)}%)</td>
                        <td>₹{invoice_data.get('cgst', 0):.2f}</td>
                    </tr>
                    <tr>
                        <td>SGST ({invoice_data.get('sgst_rate', 9)}%)</td>
                        <td>₹{invoice_data.get('sgst', 0):.2f}</td>
                    </tr>
                    <tr>
                        <th>Total Amount</th>
                        <th class="total">₹{invoice_data.get('total', 0):.2f}</th>
                    </tr>
                </table>
                
                <p><strong>GSTIN:</strong> {invoice_data.get('gstin', 'XXXXXXXXXX')}</p>
                <p><strong>SAC Code:</strong> {invoice_data.get('sac_code', '996411')}</p>
            </div>
            <p>Thank you for choosing Navigate India!</p>
            <p style="font-size: 12px; color: #666;">
                For any queries, contact us at <a href="mailto:support@navigate-india.com">support@navigate-india.com</a>
            </p>
        </div>
    </body>
    </html>
    """
    
    return await send_email(to_email, subject, "Invoice attached", html_body)


async def send_legal_notification_email(
    subject: str,
    body: str,
    sender_email: str,
    sender_name: str,
    priority: str = "normal"
) -> Dict:
    """
    Send legal/audit notification to legal team
    Also notifies admin portal for visibility
    """
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: #dc2626; color: white; padding: 20px; text-align: center; }}
            .priority-high {{ background: #fee2e2; border-left: 4px solid #dc2626; padding: 15px; margin: 20px 0; }}
            .priority-normal {{ background: #dbeafe; border-left: 4px solid #3b82f6; padding: 15px; margin: 20px 0; }}
            .content {{ padding: 20px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>⚖️ Legal/Audit Notification</h2>
            </div>
            <div class="content">
                <div class="priority-{priority}">
                    <p><strong>Priority:</strong> {priority.upper()}</p>
                </div>
                <p><strong>From:</strong> {sender_name} ({sender_email})</p>
                <p><strong>Subject:</strong> {subject}</p>
                <p><strong>Message:</strong></p>
                <p>{body}</p>
                <p><strong>Date:</strong> {datetime.utcnow().isoformat()}</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    # Send to legal team
    result = await send_email(
        to_email=config.LEGAL_EMAIL,
        subject=f"[LEGAL] {subject}",
        body=body,
        html_body=html_body,
        from_email=config.SUPPORT_EMAIL
    )
    
    # TODO: Also trigger admin portal notification via Redis
    # This will be picked up by the admin panel's notification system
    
    return result


async def send_welcome_email(to_email: str, user_name: str, user_type: str) -> Dict:
    """Send welcome email to new users"""
    subject = "Welcome to Navigate India! 🚗"
    
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 40px; text-align: center; border-radius: 10px 10px 0 0; }}
            .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
            .button {{ display: inline-block; padding: 15px 30px; background: #667eea; color: white; text-decoration: none; border-radius: 8px; margin: 20px 0; }}
            .features {{ background: white; padding: 20px; border-radius: 8px; margin: 20px 0; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🎉 Welcome to Navigate India!</h1>
                <p>India's Trusted Ride-Hailing Platform</p>
            </div>
            <div class="content">
                <h2>Hello {user_name}!</h2>
                <p>Thank you for joining Navigate India as a <strong>{user_type}</strong>.</p>
                
                <div class="features">
                    <h3>What's Next?</h3>
                    <ul>
                        <li>✅ Complete your profile verification</li>
                        <li>✅ Upload required documents</li>
                        <li>✅ Start {"driving" if user_type == "driver" else "booking rides"}!</li>
                    </ul>
                </div>
                
                <p>Need help? Our support team is available 24/7 at:</p>
                <p>📧 <a href="mailto:support@navigate-india.com">support@navigate-india.com</a></p>
                <p>🌐 <a href="https://www.navigate-india.com">www.navigate-india.com</a></p>
                
                <p>Happy {"driving" if user_type == "driver" else "riding"}!</p>
                <p><strong>Team Navigate India</strong></p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return await send_email(to_email, subject, f"Welcome to Navigate India, {user_name}!", html_body)


# ============================================================================
# BACKGROUND EMAIL TASKS
# ============================================================================

async def send_email_background(
    background_tasks: BackgroundTasks,
    to_email: str,
    subject: str,
    body: str,
    html_body: Optional[str] = None
):
    """Send email in background (non-blocking)"""
    background_tasks.add_task(send_email, to_email, subject, body, html_body)
    return {"message": "Email queued for sending"}
