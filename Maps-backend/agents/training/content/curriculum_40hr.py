"""
Navigate Driver Academy - 40 Hour Comprehensive Curriculum

This curriculum is designed to transform drivers into professional mobility experts
through psychology-based learning modules covering all aspects of ride-hailing excellence.

Total Duration: 40 hours
Modules: 12 Core Modules + 4 Advanced Modules
Languages: English, Hindi, Telugu, Tamil, Kannada
Audio: Male (30 age) and Female (25 age) voice options
"""

CURRICULUM_METADATA = {
    "version": "2.0",
    "total_hours": 40,
    "total_modules": 16,
    "passing_score": 70,
    "certificate_validity_years": 2,
    "languages": ["en", "hi", "te", "ta", "kn"],
    "audio_voices": {
        "male_30": {
            "id": "male_30",
            "name": {"en": "Arjun", "hi": "अर्जुन", "te": "అర్జున్", "ta": "அர்ஜுன்", "kn": "ಅರ್ಜುನ್"},
            "age": 30,
            "gender": "male",
            "accent": "regional",
            "description": {
                "en": "Professional male voice with clear pronunciation",
                "hi": "स्पष्ट उच्चारण के साथ पेशेवर पुरुष आवाज",
                "te": "స్పష్టమైన ఉచ్చారణతో ప్రొఫెషనల్ మేల్ వాయిస్",
                "ta": "தெளிவான உச்சரிப்புடன் தொழில்முறை ஆண் குரல்",
                "kn": "ಸ್ಪಷ್ಟ ಉಚ್ಚಾರಣೆಯೊಂದಿಗೆ ವೃತ್ತಿಪರ ಪುರುಷ ಧ್ವನಿ"
            }
        },
        "female_25": {
            "id": "female_25",
            "name": {"en": "Priya", "hi": "प्रिया", "te": "ప్రియా", "ta": "பிரியா", "kn": "ಪ್ರಿಯಾ"},
            "age": 25,
            "gender": "female",
            "accent": "regional",
            "description": {
                "en": "Friendly female voice with warm tone",
                "hi": "गर्म स्वर के साथ मैत्रीपूर्ण महिला आवाज",
                "te": "వెచ్చని టోన్‌తో ఫ్రెండ్లీ ఫీమేల్ వాయిస్",
                "ta": "அன்பான தொனியுடன் நட்பான பெண் குரல்",
                "kn": "ಬೆಚ್ಚಗಿನ ಧ್ವನಿಯೊಂದಿಗೆ ಸ್ನೇಹಪರ ಮಹಿಳಾ ಧ್ವನಿ"
            }
        }
    }
}

# 40-Hour Curriculum Structure
CURRICULUM_STRUCTURE = {
    "core_modules": [
        {
            "id": 1,
            "title": {"en": "Foundation: Your Professional Identity", "hi": "नींव: आपकी पेशेवर पहचान"},
            "duration_hours": 3,
            "lessons": 8,
            "topics": ["identity_formation", "navigate_values", "professional_mindset", "goal_setting"]
        },
        {
            "id": 2,
            "title": {"en": "Safety Mastery: Guardian Mindset", "hi": "सुरक्षा महारत: संरक्षक मानसिकता"},
            "duration_hours": 4,
            "lessons": 12,
            "topics": ["defensive_driving", "pre_trip_inspection", "emergency_protocols", "passenger_safety"]
        },
        {
            "id": 3,
            "title": {"en": "Customer Excellence: Creating Experiences", "hi": "ग्राहक उत्कृष्टता: अनुभव बनाना"},
            "duration_hours": 3.5,
            "lessons": 10,
            "topics": ["first_impressions", "communication_skills", "handling_complaints", "building_rapport"]
        },
        {
            "id": 4,
            "title": {"en": "Financial Intelligence", "hi": "वित्तीय बुद्धिमत्ता"},
            "duration_hours": 3,
            "lessons": 9,
            "topics": ["earnings_optimization", "expense_tracking", "tax_compliance", "wealth_building"]
        },
        {
            "id": 5,
            "title": {"en": "Professional Image & Branding", "hi": "पेशेवर छवि और ब्रांडिंग"},
            "duration_hours": 2.5,
            "lessons": 7,
            "topics": ["personal_grooming", "vehicle_presentation", "reputation_management", "elite_status"]
        },
        {
            "id": 6,
            "title": {"en": "Navigation Excellence", "hi": "नेविगेशन उत्कृष्टता"},
            "duration_hours": 3,
            "lessons": 9,
            "topics": ["city_knowledge", "route_optimization", "traffic_patterns", "landmark_mastery"]
        },
        {
            "id": 7,
            "title": {"en": "Emotional Intelligence & Wellness", "hi": "भावनात्मक बुद्धिमत्ता और स्वास्थ्य"},
            "duration_hours": 3.5,
            "lessons": 10,
            "topics": ["stress_management", "work_life_balance", "conflict_resolution", "mental_health"]
        },
        {
            "id": 8,
            "title": {"en": "App Mastery & Technology", "hi": "ऐप महारत और तकनीक"},
            "duration_hours": 2.5,
            "lessons": 8,
            "topics": ["app_features", "performance_metrics", "incentive_optimization", "tech_troubleshooting"]
        },
        {
            "id": 9,
            "title": {"en": "Legal & Regulatory Compliance", "hi": "कानूनी और नियामक अनुपालन"},
            "duration_hours": 3,
            "lessons": 9,
            "topics": ["traffic_laws", "licensing", "insurance", "passenger_rights", "driver_rights"]
        },
        {
            "id": 10,
            "title": {"en": "Communication Mastery", "hi": "संचार महारत"},
            "duration_hours": 2.5,
            "lessons": 7,
            "topics": ["verbal_communication", "non_verbal_cues", "language_skills", "cultural_sensitivity"]
        },
        {
            "id": 11,
            "title": {"en": "Time Management & Productivity", "hi": "समय प्रबंधन और उत्पादकता"},
            "duration_hours": 2.5,
            "lessons": 7,
            "topics": ["peak_hours", "scheduling", "efficiency", "fatigue_management"]
        },
        {
            "id": 12,
            "title": {"en": "Vehicle Care & Maintenance", "hi": "वाहन देखभाल और रखरखाव"},
            "duration_hours": 3,
            "lessons": 9,
            "topics": ["daily_maintenance", "fuel_efficiency", "breakdown_handling", "cleanliness_standards"]
        }
    ],
    "advanced_modules": [
        {
            "id": 13,
            "title": {"en": "Premium Service Excellence", "hi": "प्रीमियम सेवा उत्कृष्टता"},
            "duration_hours": 2,
            "lessons": 6,
            "topics": ["luxury_service", "corporate_clients", "airport_protocols", "vip_handling"],
            "prerequisite": [1, 3, 5]
        },
        {
            "id": 14,
            "title": {"en": "Crisis Management & Leadership", "hi": "संकट प्रबंधन और नेतृत्व"},
            "duration_hours": 2,
            "lessons": 6,
            "topics": ["emergency_leadership", "accident_response", "medical_emergencies", "security_threats"],
            "prerequisite": [2, 7]
        },
        {
            "id": 15,
            "title": {"en": "Business Growth & Entrepreneurship", "hi": "व्यापार वृद्धि और उद्यमिता"},
            "duration_hours": 2,
            "lessons": 6,
            "topics": ["fleet_ownership", "driver_mentoring", "business_expansion", "investment_strategies"],
            "prerequisite": [4, 8]
        },
        {
            "id": 16,
            "title": {"en": "Mastery Capstone & Certification", "hi": "महारत कैपस्टोन और प्रमाणन"},
            "duration_hours": 2,
            "lessons": 5,
            "topics": ["comprehensive_review", "practical_assessment", "certification_exam", "graduation"],
            "prerequisite": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
        }
    ]
}

# Certificate Templates
CERTIFICATE_TEMPLATES = {
    "basic": {
        "id": "NAV_CERT_BASIC",
        "name": {"en": "Navigate Certified Driver", "hi": "Navigate प्रमाणित ड्राइवर"},
        "requirements": {"modules": [1, 2, 3, 4, 5, 6, 7, 8], "min_score": 70},
        "validity_years": 2,
        "badge_color": "#00FFD1"
    },
    "professional": {
        "id": "NAV_CERT_PRO",
        "name": {"en": "Navigate Professional Driver", "hi": "Navigate पेशेवर ड्राइवर"},
        "requirements": {"modules": list(range(1, 13)), "min_score": 75},
        "validity_years": 2,
        "badge_color": "#FFD700"
    },
    "elite": {
        "id": "NAV_CERT_ELITE",
        "name": {"en": "Navigate Elite Driver", "hi": "Navigate एलीट ड्राइवर"},
        "requirements": {"modules": list(range(1, 17)), "min_score": 80},
        "validity_years": 3,
        "badge_color": "#E5E4E2"
    }
}
