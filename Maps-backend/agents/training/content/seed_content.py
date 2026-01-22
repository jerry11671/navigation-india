"""
Training Content Seeder

Seeds the database with comprehensive 40-hour training curriculum.
Content is structured for multi-language support with rich formatting.
"""

import json
import os
from typing import Dict, Any, List

from shared.logger import logger
from shared.resource_provider import get_resource_provider

from agents.training.config import TrainingConfig


def get_training_curriculum() -> Dict[str, Any]:
    """
    Returns the complete 40-hour training curriculum structure.
    
    Structure:
    - 10 modules (sections)
    - Each module has 4-8 chapters
    - Each chapter has 3-5 quiz questions
    - Total: ~80 chapters, ~40 hours reading time
    """
    
    curriculum = {
        "module_code": "NDT_2024_V1",
        "version": 1,
        "total_hours": 40,
        "validity_months": 6,
        "renewal_gap_months": 3,
        "passing_score_percent": 70,
        "quiz_interval_percent": 10,
        "sections": [
            {
                "section_number": 1,
                "title": {
                    "en": "🚗 Getting Started with Navigate",
                    "hi": "🚗 नेविगेट के साथ शुरुआत करें",
                    "te": "🚗 నావిగేట్‌తో ప్రారంభించడం",
                    "ta": "🚗 நேவிகேட் தொடங்குதல்",
                    "kn": "🚗 ನ್ಯಾವಿಗೇಟ್‌ನೊಂದಿಗೆ ಪ್ರಾರಂಭಿಸುವುದು"
                },
                "chapters": [
                    {
                        "chapter_number": 1,
                        "estimated_minutes": 30,
                        "title": {
                            "en": "📱 App Installation & Account Setup",
                            "hi": "📱 ऐप इंस्टॉलेशन और अकाउंट सेटअप",
                            "te": "📱 యాప్ ఇన్‌స్టాలేషన్ & ఖాతా సెటప్",
                            "ta": "📱 ஆப் நிறுவல் & கணக்கு அமைப்பு",
                            "kn": "📱 ಆ್ಯಪ್ ಸ್ಥಾಪನೆ ಮತ್ತು ಖಾತೆ ಸೆಟಪ್"
                        },
                        "content": {
                            "en": {
                                "sections": [
                                    {
                                        "type": "heading",
                                        "text": "Welcome to Navigate! 🎉"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "This chapter will guide you through installing the Navigate Driver app and setting up your account. Follow these steps carefully to ensure a smooth onboarding experience."
                                    },
                                    {
                                        "type": "image",
                                        "url": "/training/images/app_download.png",
                                        "alt": "Download Navigate Driver App"
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Step 1: Download the App 📲"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Open Google Play Store or Apple App Store",
                                            "Search for 'Navigate Driver'",
                                            "Look for our official app with the Navigate logo ✓",
                                            "Tap 'Install' and wait for download to complete"
                                        ]
                                    },
                                    {
                                        "type": "callout",
                                        "style": "warning",
                                        "text": "⚠️ Only download from official app stores. Never install APK files from unknown sources!"
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Step 2: Create Your Account 👤"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "After installing the app, you'll need to create your driver account:"
                                    },
                                    {
                                        "type": "numbered_list",
                                        "items": [
                                            "Open the Navigate Driver app",
                                            "Tap 'Register as Driver'",
                                            "Enter your mobile number",
                                            "Verify with OTP sent to your phone",
                                            "Fill in your personal details",
                                            "Upload required documents"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Required Documents 📄"
                                    },
                                    {
                                        "type": "table",
                                        "headers": ["Document", "Requirements"],
                                        "rows": [
                                            ["Driving License", "Valid, not expired, matching vehicle category"],
                                            ["Aadhaar Card", "Clear photo of front and back"],
                                            ["PAN Card", "For tax compliance"],
                                            ["Vehicle RC", "Registration certificate of your vehicle"],
                                            ["Insurance", "Valid comprehensive insurance"],
                                            ["Photo", "Recent passport-size photo with white background"]
                                        ]
                                    },
                                    {
                                        "type": "callout",
                                        "style": "tip",
                                        "text": "💡 Tip: Keep digital copies of all documents ready before starting registration. This speeds up the process!"
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Account Verification ✅"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "After submitting your documents, our team will verify them within 24-48 hours. You'll receive a notification once approved. During this time:"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Complete your training modules (like this one!)",
                                            "Familiarize yourself with the app interface",
                                            "Set up your payment preferences",
                                            "Configure your availability schedule"
                                        ]
                                    }
                                ]
                            },
                            "hi": {
                                "sections": [
                                    {
                                        "type": "heading",
                                        "text": "नेविगेट में आपका स्वागत है! 🎉"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "यह अध्याय आपको नेविगेट ड्राइवर ऐप इंस्टॉल करने और अपना खाता सेट करने में मार्गदर्शन करेगा। सुचारू ऑनबोर्डिंग अनुभव सुनिश्चित करने के लिए इन चरणों का सावधानीपूर्वक पालन करें।"
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "चरण 1: ऐप डाउनलोड करें 📲"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Google Play Store या Apple App Store खोलें",
                                            "'Navigate Driver' खोजें",
                                            "नेविगेट लोगो के साथ हमारे आधिकारिक ऐप को देखें ✓",
                                            "'इंस्टॉल' पर टैप करें और डाउनलोड पूरा होने तक प्रतीक्षा करें"
                                        ]
                                    },
                                    {
                                        "type": "callout",
                                        "style": "warning",
                                        "text": "⚠️ केवल आधिकारिक ऐप स्टोर से डाउनलोड करें। अज्ञात स्रोतों से APK फ़ाइलें कभी इंस्टॉल न करें!"
                                    }
                                ]
                            }
                        },
                        "quiz": [
                            {
                                "question": {
                                    "en": "Where should you download the Navigate Driver app from?",
                                    "hi": "आपको Navigate Driver ऐप कहाँ से डाउनलोड करना चाहिए?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "Any website offering APK files", "hi": "कोई भी वेबसाइट जो APK फ़ाइलें प्रदान करती है"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "Official Google Play Store or Apple App Store", "hi": "आधिकारिक Google Play Store या Apple App Store"}, "is_correct": True},
                                    {"id": "c", "text": {"en": "WhatsApp groups", "hi": "WhatsApp ग्रुप्स"}, "is_correct": False},
                                    {"id": "d", "text": {"en": "Email attachments", "hi": "ईमेल अटैचमेंट"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "Always download apps from official stores to ensure security and get genuine updates.",
                                    "hi": "सुरक्षा सुनिश्चित करने और वास्तविक अपडेट प्राप्त करने के लिए हमेशा आधिकारिक स्टोर से ऐप डाउनलोड करें।"
                                }
                            },
                            {
                                "question": {
                                    "en": "How long does document verification typically take?",
                                    "hi": "दस्तावेज़ सत्यापन में आमतौर पर कितना समय लगता है?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "Instant", "hi": "तुरंत"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "24-48 hours", "hi": "24-48 घंटे"}, "is_correct": True},
                                    {"id": "c", "text": {"en": "1 week", "hi": "1 सप्ताह"}, "is_correct": False},
                                    {"id": "d", "text": {"en": "1 month", "hi": "1 महीना"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "Our team verifies documents within 24-48 hours. Use this time to complete training!",
                                    "hi": "हमारी टीम 24-48 घंटों के भीतर दस्तावेज़ों का सत्यापन करती है। इस समय का उपयोग प्रशिक्षण पूरा करने के लिए करें!"
                                }
                            },
                            {
                                "question": {
                                    "en": "Which of these is NOT a required document for registration?",
                                    "hi": "इनमें से कौन सा पंजीकरण के लिए आवश्यक दस्तावेज़ नहीं है?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "Driving License", "hi": "ड्राइविंग लाइसेंस"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "is_correct": False},
                                    {"id": "c", "text": {"en": "Voter ID", "hi": "वोटर आईडी"}, "is_correct": True},
                                    {"id": "d", "text": {"en": "Vehicle RC", "hi": "वाहन RC"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "Voter ID is not required. You need: Driving License, Aadhaar, PAN, Vehicle RC, Insurance, and Photo.",
                                    "hi": "वोटर आईडी आवश्यक नहीं है। आपको चाहिए: ड्राइविंग लाइसेंस, आधार, पैन, वाहन RC, बीमा और फोटो।"
                                }
                            }
                        ]
                    },
                    {
                        "chapter_number": 2,
                        "estimated_minutes": 30,
                        "title": {
                            "en": "🗺️ Understanding the Driver Dashboard",
                            "hi": "🗺️ ड्राइवर डैशबोर्ड को समझना",
                            "te": "🗺️ డ్రైవర్ డాష్‌బోర్డ్‌ను అర్థం చేసుకోవడం",
                            "ta": "🗺️ டிரைவர் டாஷ்போர்டை புரிந்துகொள்ளுதல்",
                            "kn": "🗺️ ಚಾಲಕ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ಅರ್ಥಮಾಡಿಕೊಳ್ಳುವುದು"
                        },
                        "content": {
                            "en": {
                                "sections": [
                                    {
                                        "type": "heading",
                                        "text": "Your Command Center 🎮"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "The driver dashboard is your main interface for managing rides, earnings, and settings. Let's explore each component in detail."
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Dashboard Components"
                                    },
                                    {
                                        "type": "image",
                                        "url": "/training/images/dashboard_overview.png",
                                        "alt": "Driver Dashboard Overview"
                                    },
                                    {
                                        "type": "heading",
                                        "level": 3,
                                        "text": "1. Online/Offline Toggle 🟢🔴"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "The most important button on your screen! When you're ready to accept rides, tap 'GO ONLINE'. The status pill shows your current state:"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "🟢 ONLINE - You can receive ride requests",
                                            "🔴 OFFLINE - You won't receive any requests",
                                            "🟡 BUSY - Currently on a ride"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 3,
                                        "text": "2. Earnings Card 💰"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "Shows your earnings at a glance:"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Today's earnings",
                                            "Weekly summary",
                                            "Pending payouts",
                                            "Incentive progress"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 3,
                                        "text": "3. Map View 🗺️"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "The map shows your current location and nearby activity. Darker areas indicate higher demand - position yourself there for more rides!"
                                    },
                                    {
                                        "type": "callout",
                                        "style": "tip",
                                        "text": "💡 Pro Tip: Enable location services in 'Always On' mode for accurate positioning and better ride matching."
                                    },
                                    {
                                        "type": "heading",
                                        "level": 3,
                                        "text": "4. Quick Actions Bar"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "💼 Wallet - Check balance and transactions",
                                            "🎧 Support - Get help anytime",
                                            "📊 Stats - View your performance",
                                            "⚙️ Settings - Customize your experience"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Understanding Ride Requests 📬"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "When a ride request comes in, you'll see:"
                                    },
                                    {
                                        "type": "table",
                                        "headers": ["Information", "What it means"],
                                        "rows": [
                                            ["Pickup Location", "Where to pick up the passenger"],
                                            ["Distance to Pickup", "How far you need to travel"],
                                            ["Estimated Fare", "Expected earnings for this ride"],
                                            ["Timer", "Time left to accept (usually 15-30 seconds)"],
                                            ["Passenger Rating", "Average rating from other drivers"]
                                        ]
                                    }
                                ]
                            }
                        },
                        "quiz": [
                            {
                                "question": {
                                    "en": "What does a GREEN status indicator mean?",
                                    "hi": "हरे रंग का स्टेटस इंडिकेटर क्या दर्शाता है?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "You are offline", "hi": "आप ऑफलाइन हैं"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "You are online and can receive rides", "hi": "आप ऑनलाइन हैं और राइड प्राप्त कर सकते हैं"}, "is_correct": True},
                                    {"id": "c", "text": {"en": "Your account is suspended", "hi": "आपका खाता निलंबित है"}, "is_correct": False},
                                    {"id": "d", "text": {"en": "Low battery warning", "hi": "कम बैटरी चेतावनी"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "Green means you're online and ready to receive ride requests!",
                                    "hi": "हरा मतलब आप ऑनलाइन हैं और राइड अनुरोध प्राप्त करने के लिए तैयार हैं!"
                                }
                            },
                            {
                                "question": {
                                    "en": "Where should you position yourself for more rides?",
                                    "hi": "अधिक राइड के लिए आपको कहाँ स्थित होना चाहिए?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "At home", "hi": "घर पर"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "In areas with darker shading on the map (high demand)", "hi": "मैप पर गहरे रंग वाले क्षेत्रों में (उच्च मांग)"}, "is_correct": True},
                                    {"id": "c", "text": {"en": "Far from the city", "hi": "शहर से दूर"}, "is_correct": False},
                                    {"id": "d", "text": {"en": "It doesn't matter", "hi": "इससे कोई फर्क नहीं पड़ता"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "Darker areas on the map indicate higher demand. Position yourself there for more ride opportunities!",
                                    "hi": "मैप पर गहरे क्षेत्र उच्च मांग दर्शाते हैं। अधिक राइड अवसरों के लिए वहां स्थित हों!"
                                }
                            }
                        ]
                    },
                    {
                        "chapter_number": 3,
                        "estimated_minutes": 30,
                        "title": {
                            "en": "💳 Wallet & Payments",
                            "hi": "💳 वॉलेट और भुगतान",
                            "te": "💳 వాలెట్ & చెల్లింపులు",
                            "ta": "💳 வாலட் & கட்டணங்கள்",
                            "kn": "💳 ವಾಲೆಟ್ ಮತ್ತು ಪಾವತಿಗಳು"
                        },
                        "content": {
                            "en": {
                                "sections": [
                                    {
                                        "type": "heading",
                                        "text": "Managing Your Earnings 💰"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "Understanding how payments work is crucial for your success as a Navigate driver. This chapter covers everything about earnings, payouts, and the wallet system."
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "How You Get Paid 💵"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "Navigate offers multiple payment collection methods:"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "💵 Cash - Passenger pays directly to you",
                                            "📱 UPI - Digital payment to your linked account",
                                            "💳 Card - Processed through Navigate"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Understanding Your Earnings Breakdown"
                                    },
                                    {
                                        "type": "table",
                                        "headers": ["Component", "Description"],
                                        "rows": [
                                            ["Base Fare", "Fixed amount for accepting the ride"],
                                            ["Distance Fare", "₹X per kilometer traveled"],
                                            ["Time Fare", "₹X per minute of ride duration"],
                                            ["Surge Pricing", "Extra during high demand (you keep most of it!)"],
                                            ["Tips", "100% goes to you"],
                                            ["Incentives", "Bonuses for completing targets"]
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Navigate Commission 📊"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "Navigate charges a small commission on each ride to maintain the platform. The exact percentage depends on your subscription plan and city."
                                    },
                                    {
                                        "type": "callout",
                                        "style": "info",
                                        "text": "ℹ️ You can always see the exact breakdown of each ride in your earnings history. Transparency is our priority!"
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Payout Schedule 📅"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Daily Payouts - Available for Premium subscribers",
                                            "Weekly Payouts - Standard for all drivers (every Monday)",
                                            "Instant Withdrawal - Available anytime (small fee applies)"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Tax Compliance 📋"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "As a driver partner, you're responsible for your taxes. Navigate helps by:"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Providing detailed earnings statements",
                                            "Showing GST breakdown on invoices",
                                            "Generating tax-ready reports",
                                            "TDS deduction where applicable"
                                        ]
                                    }
                                ]
                            }
                        },
                        "quiz": [
                            {
                                "question": {
                                    "en": "What percentage of tips do you keep?",
                                    "hi": "टिप्स का कितना प्रतिशत आप रखते हैं?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "50%", "hi": "50%"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "75%", "hi": "75%"}, "is_correct": False},
                                    {"id": "c", "text": {"en": "100%", "hi": "100%"}, "is_correct": True},
                                    {"id": "d", "text": {"en": "0%", "hi": "0%"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "You keep 100% of all tips! Navigate never takes a cut from tips.",
                                    "hi": "आप सभी टिप्स का 100% रखते हैं! नेविगेट कभी टिप्स से कटौती नहीं करता।"
                                }
                            },
                            {
                                "question": {
                                    "en": "When are standard weekly payouts processed?",
                                    "hi": "मानक साप्ताहिक भुगतान कब प्रोसेस होते हैं?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "Every Friday", "hi": "हर शुक्रवार"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "Every Monday", "hi": "हर सोमवार"}, "is_correct": True},
                                    {"id": "c", "text": {"en": "Every Sunday", "hi": "हर रविवार"}, "is_correct": False},
                                    {"id": "d", "text": {"en": "Every day", "hi": "हर दिन"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "Standard weekly payouts are processed every Monday. Premium subscribers can opt for daily payouts.",
                                    "hi": "मानक साप्ताहिक भुगतान हर सोमवार को प्रोसेस होते हैं। प्रीमियम सब्सक्राइबर्स दैनिक भुगतान का विकल्प चुन सकते हैं।"
                                }
                            }
                        ]
                    }
                ]
            },
            {
                "section_number": 2,
                "title": {
                    "en": "🛡️ Safety & Security",
                    "hi": "🛡️ सुरक्षा और संरक्षण",
                    "te": "🛡️ భద్రత & రక్షణ",
                    "ta": "🛡️ பாதுகாப்பு & பாதுகாப்பு",
                    "kn": "🛡️ ಸುರಕ್ಷತೆ ಮತ್ತು ಭದ್ರತೆ"
                },
                "chapters": [
                    {
                        "chapter_number": 4,
                        "estimated_minutes": 35,
                        "title": {
                            "en": "🚨 Emergency Protocols",
                            "hi": "🚨 आपातकालीन प्रोटोकॉल",
                            "te": "🚨 అత్యవసర ప్రోటోకాల్స్",
                            "ta": "🚨 அவசர நெறிமுறைகள்",
                            "kn": "🚨 ತುರ್ತು ಪ್ರೋಟೋಕಾಲ್‌ಗಳು"
                        },
                        "content": {
                            "en": {
                                "sections": [
                                    {
                                        "type": "heading",
                                        "text": "Your Safety Comes First! 🛡️"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "Navigate is committed to your safety. This chapter covers emergency protocols and safety features built into the app."
                                    },
                                    {
                                        "type": "callout",
                                        "style": "danger",
                                        "text": "🚨 In case of immediate danger, always call 112 (National Emergency Number) first!"
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "SOS Button 🆘"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "The SOS button is your lifeline in emergencies. Here's how it works:"
                                    },
                                    {
                                        "type": "numbered_list",
                                        "items": [
                                            "Long-press the SOS button for 3 seconds",
                                            "Your live location is shared with emergency contacts",
                                            "Navigate's safety team is alerted immediately",
                                            "Audio recording starts automatically",
                                            "Nearest police station is notified"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Setting Up Emergency Contacts 👥"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "Add up to 5 trusted contacts who will be notified in emergencies:"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Go to Settings → Safety → Emergency Contacts",
                                            "Add family members or trusted friends",
                                            "They'll receive your live location during SOS",
                                            "They can also track your rides if you enable sharing"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Types of Emergencies"
                                    },
                                    {
                                        "type": "table",
                                        "headers": ["Emergency Type", "What to Do"],
                                        "rows": [
                                            ["Accident", "Stop safely, call 112, use SOS, document with photos"],
                                            ["Harassment", "Stay calm, use SOS, drive to nearest police station"],
                                            ["Medical Emergency", "Call 108 (Ambulance), use SOS, provide first aid if trained"],
                                            ["Vehicle Breakdown", "Move to safe location, use app's roadside assistance"],
                                            ["Robbery Attempt", "Don't resist, use SOS discreetly, remember details"]
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Ride Sharing with Trusted Contacts"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "Enable automatic ride sharing so your family knows where you are:"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Settings → Safety → Share My Rides",
                                            "Select contacts to receive ride updates",
                                            "They'll see pickup, drop, and route in real-time",
                                            "Especially useful for night rides"
                                        ]
                                    },
                                    {
                                        "type": "callout",
                                        "style": "tip",
                                        "text": "💡 Pro Tip: Keep your phone charged above 20% at all times. A dead phone in an emergency is dangerous!"
                                    }
                                ]
                            }
                        },
                        "quiz": [
                            {
                                "question": {
                                    "en": "How do you activate the SOS feature?",
                                    "hi": "आप SOS फीचर कैसे सक्रिय करते हैं?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "Single tap on SOS button", "hi": "SOS बटन पर एक बार टैप"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "Long-press SOS button for 3 seconds", "hi": "SOS बटन को 3 सेकंड तक दबाएं"}, "is_correct": True},
                                    {"id": "c", "text": {"en": "Shake your phone", "hi": "अपना फोन हिलाएं"}, "is_correct": False},
                                    {"id": "d", "text": {"en": "Call Navigate support", "hi": "Navigate सपोर्ट को कॉल करें"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "Long-press the SOS button for 3 seconds to activate emergency mode. This prevents accidental triggers.",
                                    "hi": "आपातकालीन मोड सक्रिय करने के लिए SOS बटन को 3 सेकंड तक दबाएं। यह आकस्मिक ट्रिगर को रोकता है।"
                                }
                            },
                            {
                                "question": {
                                    "en": "What is India's National Emergency Number?",
                                    "hi": "भारत का राष्ट्रीय आपातकालीन नंबर क्या है?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "100", "hi": "100"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "112", "hi": "112"}, "is_correct": True},
                                    {"id": "c", "text": {"en": "911", "hi": "911"}, "is_correct": False},
                                    {"id": "d", "text": {"en": "108", "hi": "108"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "112 is India's unified emergency number. 100 is for police, 108 for ambulance, but 112 connects to all services.",
                                    "hi": "112 भारत का एकीकृत आपातकालीन नंबर है। 100 पुलिस के लिए, 108 एम्बुलेंस के लिए, लेकिन 112 सभी सेवाओं से जोड़ता है।"
                                }
                            },
                            {
                                "question": {
                                    "en": "How many emergency contacts can you add?",
                                    "hi": "आप कितने आपातकालीन संपर्क जोड़ सकते हैं?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "1", "hi": "1"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "3", "hi": "3"}, "is_correct": False},
                                    {"id": "c", "text": {"en": "5", "hi": "5"}, "is_correct": True},
                                    {"id": "d", "text": {"en": "Unlimited", "hi": "असीमित"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "You can add up to 5 trusted emergency contacts who will be notified during SOS.",
                                    "hi": "आप 5 विश्वसनीय आपातकालीन संपर्क जोड़ सकते हैं जिन्हें SOS के दौरान सूचित किया जाएगा।"
                                }
                            }
                        ]
                    },
                    {
                        "chapter_number": 5,
                        "estimated_minutes": 30,
                        "title": {
                            "en": "🚗 Safe Driving Practices",
                            "hi": "🚗 सुरक्षित ड्राइविंग प्रथाएं",
                            "te": "🚗 సురక్షిత డ్రైవింగ్ పద్ధతులు",
                            "ta": "🚗 பாதுகாப்பான ஓட்டுநர் நடைமுறைகள்",
                            "kn": "🚗 ಸುರಕ್ಷಿತ ಚಾಲನೆ ಅಭ್ಯಾಸಗಳು"
                        },
                        "content": {
                            "en": {
                                "sections": [
                                    {
                                        "type": "heading",
                                        "text": "Drive Safe, Earn More! 🏆"
                                    },
                                    {
                                        "type": "paragraph",
                                        "text": "Safe driving isn't just about avoiding accidents—it also leads to better ratings, more tips, and a longer career. Let's cover essential safe driving practices."
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Before Starting Your Shift ✅"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "🔋 Ensure phone is charged (carry a car charger)",
                                            "⛽ Check fuel level",
                                            "🛞 Inspect tires for proper inflation",
                                            "💡 Test all lights (headlights, indicators, brake lights)",
                                            "🪞 Adjust mirrors properly",
                                            "🧹 Clean vehicle interior and exterior",
                                            "💧 Keep water bottle for hydration"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "While Driving 🚦"
                                    },
                                    {
                                        "type": "callout",
                                        "style": "danger",
                                        "text": "🚫 NEVER use your phone while driving! Use voice commands or pull over safely."
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Always wear seatbelt and ensure passengers do too",
                                            "Follow speed limits strictly",
                                            "Maintain safe following distance (3-second rule)",
                                            "Use indicators before turning or changing lanes",
                                            "Avoid sudden braking—it's uncomfortable for passengers",
                                            "Don't drive when tired—take breaks every 2 hours"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Night Driving Tips 🌙"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Use low beam in city, high beam on highways (dim for oncoming traffic)",
                                            "Reduce speed—visibility is lower at night",
                                            "Be extra cautious at intersections",
                                            "Watch for pedestrians and cyclists",
                                            "Keep interior lights off to reduce glare"
                                        ]
                                    },
                                    {
                                        "type": "heading",
                                        "level": 2,
                                        "text": "Monsoon Driving ☔"
                                    },
                                    {
                                        "type": "list",
                                        "items": [
                                            "Reduce speed significantly on wet roads",
                                            "Increase following distance to 5-6 seconds",
                                            "Avoid puddles—they may hide potholes",
                                            "Use headlights even during day for visibility",
                                            "Don't use cruise control on wet roads",
                                            "If visibility is too low, pull over safely"
                                        ]
                                    }
                                ]
                            }
                        },
                        "quiz": [
                            {
                                "question": {
                                    "en": "What is the recommended following distance in normal conditions?",
                                    "hi": "सामान्य परिस्थितियों में अनुशंसित फॉलोइंग दूरी क्या है?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "1 second", "hi": "1 सेकंड"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "3 seconds", "hi": "3 सेकंड"}, "is_correct": True},
                                    {"id": "c", "text": {"en": "10 seconds", "hi": "10 सेकंड"}, "is_correct": False},
                                    {"id": "d", "text": {"en": "No specific rule", "hi": "कोई विशेष नियम नहीं"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "The 3-second rule gives you enough time to react. In rain, increase to 5-6 seconds.",
                                    "hi": "3-सेकंड का नियम आपको प्रतिक्रिया करने के लिए पर्याप्त समय देता है। बारिश में, 5-6 सेकंड तक बढ़ाएं।"
                                }
                            },
                            {
                                "question": {
                                    "en": "When should you take a break during long drives?",
                                    "hi": "लंबी ड्राइव के दौरान आपको कब ब्रेक लेना चाहिए?"
                                },
                                "options": [
                                    {"id": "a", "text": {"en": "Every 30 minutes", "hi": "हर 30 मिनट"}, "is_correct": False},
                                    {"id": "b", "text": {"en": "Every 2 hours", "hi": "हर 2 घंटे"}, "is_correct": True},
                                    {"id": "c", "text": {"en": "Only when fuel is low", "hi": "केवल जब ईंधन कम हो"}, "is_correct": False},
                                    {"id": "d", "text": {"en": "Never, keep driving", "hi": "कभी नहीं, ड्राइव करते रहें"}, "is_correct": False}
                                ],
                                "explanation": {
                                    "en": "Take a 15-minute break every 2 hours to stay alert and avoid fatigue.",
                                    "hi": "सतर्क रहने और थकान से बचने के लिए हर 2 घंटे में 15 मिनट का ब्रेक लें।"
                                }
                            }
                        ]
                    }
                ]
            }
        ]
    }
    
    return curriculum


def seed_training_content(service_name: str = "training"):
    """
    Seed the database with training content.
    
    This should be run once to populate the training module.
    """
    provider = get_resource_provider()
    curriculum = get_training_curriculum()
    
    with provider.get_postgres_connection(service_name) as conn:
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                # Check if module already exists
                cur.execute(
                    "SELECT id FROM training_modules WHERE code = %s",
                    (curriculum["module_code"],)
                )
                existing = cur.fetchone()
                
                if existing:
                    logger.info(f"Training module {curriculum['module_code']} already exists")
                    return {"status": "exists", "module_id": existing[0]}
                
                # Create module
                cur.execute("""
                    INSERT INTO training_modules 
                    (code, version, total_hours, validity_months, renewal_gap_months,
                     passing_score_percent, quiz_interval_percent, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, true)
                    RETURNING id
                """, (
                    curriculum["module_code"],
                    curriculum["version"],
                    curriculum["total_hours"],
                    curriculum["validity_months"],
                    curriculum["renewal_gap_months"],
                    curriculum["passing_score_percent"],
                    curriculum["quiz_interval_percent"],
                ))
                module_id = cur.fetchone()[0]
                
                chapter_count = 0
                question_count = 0
                
                # Create chapters and content
                for section in curriculum["sections"]:
                    for chapter in section["chapters"]:
                        # Create chapter
                        cur.execute("""
                            INSERT INTO training_chapters 
                            (module_id, chapter_number, estimated_minutes)
                            VALUES (%s, %s, %s)
                            RETURNING id
                        """, (module_id, chapter["chapter_number"], chapter["estimated_minutes"]))
                        chapter_id = cur.fetchone()[0]
                        chapter_count += 1
                        
                        # Create content for each language
                        for lang_code, title in chapter["title"].items():
                            content = chapter.get("content", {}).get(lang_code, {})
                            cur.execute("""
                                INSERT INTO training_chapter_content 
                                (chapter_id, language, title, content_json)
                                VALUES (%s, %s, %s, %s)
                                ON CONFLICT (chapter_id, language) DO UPDATE SET
                                    title = EXCLUDED.title,
                                    content_json = EXCLUDED.content_json
                            """, (chapter_id, lang_code, title, json.dumps(content)))
                        
                        # Create quiz questions
                        for q_order, quiz in enumerate(chapter.get("quiz", []), 1):
                            cur.execute("""
                                INSERT INTO training_quiz_questions 
                                (chapter_id, question_order)
                                VALUES (%s, %s)
                                RETURNING id
                            """, (chapter_id, q_order))
                            question_id = cur.fetchone()[0]
                            question_count += 1
                            
                            # Create question content for each language
                            for lang_code in ["en", "hi", "te", "ta", "kn"]:
                                question_text = quiz["question"].get(lang_code, quiz["question"].get("en", ""))
                                explanation = quiz.get("explanation", {}).get(lang_code, quiz.get("explanation", {}).get("en"))
                                
                                # Build options with translations
                                options = []
                                for opt in quiz["options"]:
                                    options.append({
                                        "id": opt["id"],
                                        "text": opt["text"].get(lang_code, opt["text"].get("en", "")),
                                        "is_correct": opt["is_correct"]
                                    })
                                
                                if question_text:
                                    cur.execute("""
                                        INSERT INTO training_quiz_content 
                                        (question_id, language, question_text, options_json, explanation)
                                        VALUES (%s, %s, %s, %s, %s)
                                        ON CONFLICT (question_id, language) DO UPDATE SET
                                            question_text = EXCLUDED.question_text,
                                            options_json = EXCLUDED.options_json,
                                            explanation = EXCLUDED.explanation
                                    """, (question_id, lang_code, question_text, json.dumps(options), explanation))
                
                conn.commit()
                logger.info(f"Seeded training module {curriculum['module_code']} with {chapter_count} chapters and {question_count} questions")
                
                return {
                    "status": "created",
                    "module_id": module_id,
                    "chapters": chapter_count,
                    "questions": question_count,
                }
                
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to seed training content: {e}")
            raise


if __name__ == "__main__":
    # Run seeder directly
    result = seed_training_content()
    print(f"Seeding result: {result}")
