"""
Navigate India Driver Certification Standard (NIDCS)

Industry-standard framework designed to become the benchmark for
ride-hailing driver certification in India.

This framework aligns with:
- Motor Vehicles Act 2019
- Central Motor Vehicle Rules
- State Transport Authority Guidelines
- International best practices (Uber Pro, Lyft Rewards equivalents)
"""

CERTIFICATION_FRAMEWORK = {
    "standard_name": "Navigate India Driver Certification Standard",
    "standard_code": "NIDCS-2024",
    "version": "1.0",
    "effective_date": "2024-01-01",
    
    "governing_principles": {
        "safety_first": "All assessments prioritize passenger and road safety",
        "psychology_based": "Training grounded in behavioral psychology research",
        "crisis_ready": "Drivers prepared for emergency situations",
        "culturally_aware": "Content respects India's diverse cultures",
        "continuously_updated": "Curriculum updated based on industry feedback"
    },
    
    "certification_tiers": {
        "certified_driver": {
            "badge": "🥉",
            "color": "#00FFD1",
            "requirements": {
                "training_hours": 20,
                "modules_completed": 8,
                "exam_score": 70,
                "practical_rides": 0
            },
            "benefits": [
                "Navigate Certified Driver badge on profile",
                "Priority customer support",
                "Access to basic incentive programs",
                "Digital certificate for personal use"
            ],
            "validity_years": 2
        },
        "professional_driver": {
            "badge": "🥈",
            "color": "#FFD700",
            "requirements": {
                "training_hours": 30,
                "modules_completed": 12,
                "exam_score": 75,
                "practical_rides": 100,
                "minimum_rating": 4.5,
                "basic_cert_required": True
            },
            "benefits": [
                "Navigate Professional Driver badge",
                "10% incentive boost on all rides",
                "Priority ride matching",
                "Access to premium ride categories",
                "Professional development resources",
                "Printable certificate for display"
            ],
            "validity_years": 2
        },
        "elite_driver": {
            "badge": "🥇",
            "color": "#E5E4E2",
            "requirements": {
                "training_hours": 40,
                "modules_completed": 16,
                "exam_score": 80,
                "practical_rides": 500,
                "minimum_rating": 4.8,
                "professional_cert_required": True
            },
            "benefits": [
                "Navigate Elite Driver badge (Platinum)",
                "20% incentive boost on all rides",
                "First priority for premium/corporate rides",
                "Airport pickup priority",
                "Dedicated Elite support line",
                "Annual recognition ceremony invitation",
                "Framed certificate with verification QR",
                "LinkedIn certification badge"
            ],
            "validity_years": 3
        }
    },
    
    "assessment_domains": {
        "driver_psychology": {
            "weight": 25,
            "description": "Understanding of behavioral psychology, emotional regulation, and professional mindset",
            "key_competencies": [
                "Growth mindset and continuous improvement",
                "Emotional regulation under stress",
                "Cognitive bias awareness",
                "Professional identity formation",
                "Motivation and goal-setting",
                "Resilience and burnout prevention"
            ]
        },
        "crisis_management": {
            "weight": 25,
            "description": "Ability to handle emergencies, accidents, and difficult situations",
            "key_competencies": [
                "Emergency response protocols (REACT)",
                "Medical emergency recognition",
                "Accident scene management",
                "De-escalation techniques",
                "Natural disaster response",
                "Security threat handling",
                "Mental health crisis support"
            ]
        },
        "safety_protocols": {
            "weight": 20,
            "description": "Knowledge of defensive driving and safety procedures",
            "key_competencies": [
                "Defensive driving techniques",
                "Pre-trip vehicle inspection",
                "Fatigue management",
                "Weather condition driving",
                "Night driving safety",
                "Passenger safety protocols"
            ]
        },
        "customer_excellence": {
            "weight": 15,
            "description": "Customer service skills and passenger experience",
            "key_competencies": [
                "GREET protocol mastery",
                "Communication skills",
                "Cultural sensitivity",
                "Complaint handling",
                "Premium service delivery",
                "Accessibility awareness"
            ]
        },
        "legal_compliance": {
            "weight": 15,
            "description": "Knowledge of traffic laws and regulatory requirements",
            "key_competencies": [
                "Traffic rules and penalties",
                "Document requirements",
                "Insurance understanding",
                "Passenger rights",
                "Driver rights",
                "Platform policies"
            ]
        }
    },
    
    "question_standards": {
        "chapter_completion": {
            "minimum_questions": 5,
            "question_types": ["multiple_choice", "scenario_based"],
            "passing_score": 70,
            "retry_allowed": True,
            "retry_cooldown_hours": 4
        },
        "certification_exam": {
            "basic": {"questions": 30, "time_minutes": 45, "passing": 70},
            "professional": {"questions": 50, "time_minutes": 60, "passing": 75},
            "elite": {"questions": 75, "time_minutes": 90, "passing": 80}
        },
        "question_quality": {
            "scenario_based_minimum": 40,
            "psychology_integration": True,
            "real_world_relevance": True,
            "multi_language_required": True,
            "cultural_appropriateness": True
        }
    },
    
    "industry_recognition": {
        "government_alignment": [
            "Motor Vehicles Act 2019 - Section 9 (Licensing)",
            "Central Motor Vehicle Rules - Rule 3 (Competency)",
            "State Transport Authority commercial vehicle guidelines"
        ],
        "industry_partnerships": [
            "Potential alignment with NSDC (National Skill Development Corporation)",
            "Recognition by transport unions and associations",
            "Corporate fleet partner recognition"
        ],
        "international_benchmarks": [
            "Uber Pro certification equivalency",
            "Lyft Rewards program alignment",
            "International Road Transport Union standards"
        ]
    },
    
    "certificate_specifications": {
        "format": "A4 Landscape (297mm x 210mm)",
        "security_features": [
            "Unique certificate ID with checksum",
            "QR code linking to verification portal",
            "Digital signature of Program Director",
            "Holographic seal (physical copies)",
            "Tamper-evident design"
        ],
        "verification": {
            "online_portal": "navigate.app/verify/{certificate_id}",
            "api_endpoint": "/api/v1/certificates/verify",
            "public_registry": True
        },
        "languages": ["English", "Hindi", "Telugu", "Tamil", "Kannada"]
    }
}

# Standard questions that MUST appear in every certification exam
MANDATORY_CERTIFICATION_QUESTIONS = {
    "psychology_mandatory": [
        {
            "id": "mand_psy_1",
            "question": {
                "en": "What is the most important factor that distinguishes a professional driver from an average driver?",
                "hi": "एक पेशेवर ड्राइवर को औसत ड्राइवर से अलग करने वाला सबसे महत्वपूर्ण कारक क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "The vehicle they drive"},
                    {"id": "b", "text": "Their mindset and commitment to excellence"},
                    {"id": "c", "text": "Years of experience"},
                    {"id": "d", "text": "Number of rides completed"}
                ]
            },
            "correct": "b",
            "mandatory_for": ["basic", "professional", "elite"]
        },
        {
            "id": "mand_psy_2",
            "question": {
                "en": "When you receive negative feedback, what is the psychologically healthy response?",
                "hi": "जब आपको नकारात्मक प्रतिक्रिया मिलती है, तो मनोवैज्ञानिक रूप से स्वस्थ प्रतिक्रिया क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Ignore it completely"},
                    {"id": "b", "text": "Get angry and defensive"},
                    {"id": "c", "text": "Reflect, learn what you can, then move forward"},
                    {"id": "d", "text": "Stop driving for a week"}
                ]
            },
            "correct": "c",
            "mandatory_for": ["basic", "professional", "elite"]
        }
    ],
    
    "crisis_mandatory": [
        {
            "id": "mand_crisis_1",
            "question": {
                "en": "What is the FIRST thing you should do in any emergency situation?",
                "hi": "किसी भी आपातकालीन स्थिति में आपको सबसे पहले क्या करना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Call the police immediately"},
                    {"id": "b", "text": "Remain calm and assess the situation"},
                    {"id": "c", "text": "Drive away quickly"},
                    {"id": "d", "text": "Take photos for evidence"}
                ]
            },
            "correct": "b",
            "mandatory_for": ["basic", "professional", "elite"]
        },
        {
            "id": "mand_crisis_2",
            "question": {
                "en": "A passenger appears to be having a medical emergency. What are the correct emergency numbers?",
                "hi": "एक यात्री को मेडिकल इमरजेंसी होती दिख रही है। सही आपातकालीन नंबर क्या हैं?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "100 for everything"},
                    {"id": "b", "text": "108 Ambulance, 100 Police, 101 Fire, 112 Unified"},
                    {"id": "c", "text": "911 like in movies"},
                    {"id": "d", "text": "Call Navigate support only"}
                ]
            },
            "correct": "b",
            "mandatory_for": ["basic", "professional", "elite"]
        },
        {
            "id": "mand_crisis_3",
            "question": {
                "en": "If a passenger becomes aggressive and you feel unsafe, what should you do?",
                "hi": "यदि कोई यात्री आक्रामक हो जाए और आप असुरक्षित महसूस करें, तो आपको क्या करना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Argue back to defend yourself"},
                    {"id": "b", "text": "Stay calm, pull over in a safe public area, ask them to exit, use SOS"},
                    {"id": "c", "text": "Speed up to reach destination faster"},
                    {"id": "d", "text": "Threaten to call police"}
                ]
            },
            "correct": "b",
            "mandatory_for": ["basic", "professional", "elite"]
        }
    ],
    
    "safety_mandatory": [
        {
            "id": "mand_safety_1",
            "question": {
                "en": "What is the legal blood alcohol limit for commercial drivers in India?",
                "hi": "भारत में वाणिज्यिक ड्राइवरों के लिए कानूनी रक्त अल्कोहल सीमा क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "0.03%"},
                    {"id": "b", "text": "0.05%"},
                    {"id": "c", "text": "Zero tolerance - 0%"},
                    {"id": "d", "text": "0.08%"}
                ]
            },
            "correct": "c",
            "mandatory_for": ["basic", "professional", "elite"]
        },
        {
            "id": "mand_safety_2",
            "question": {
                "en": "What is the safe following distance in normal driving conditions?",
                "hi": "सामान्य ड्राइविंग परिस्थितियों में सुरक्षित फॉलोइंग दूरी क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "1 second"},
                    {"id": "b", "text": "2 seconds"},
                    {"id": "c", "text": "3 seconds"},
                    {"id": "d", "text": "5 seconds"}
                ]
            },
            "correct": "c",
            "mandatory_for": ["basic", "professional", "elite"]
        }
    ]
}
