"""
Navigate Driver Academy - Standardized Question Bank

Industry-standard assessment questions for ride-hailing driver certification.
Focused on psychology, crisis management, and professional excellence.

This question bank is designed to become the gold standard for driver
certification in India, ensuring Navigate-certified drivers are recognized
for their superior training and professionalism.
"""

# Question difficulty levels
DIFFICULTY_BASIC = "basic"
DIFFICULTY_INTERMEDIATE = "intermediate"
DIFFICULTY_ADVANCED = "advanced"
DIFFICULTY_EXPERT = "expert"

# Question categories aligned with industry standards
CATEGORY_PSYCHOLOGY = "driver_psychology"
CATEGORY_CRISIS = "crisis_management"
CATEGORY_SAFETY = "safety_protocols"
CATEGORY_CUSTOMER = "customer_excellence"
CATEGORY_LEGAL = "legal_compliance"
CATEGORY_FINANCIAL = "financial_literacy"
CATEGORY_WELLNESS = "emotional_wellness"
CATEGORY_NAVIGATION = "navigation_mastery"

# Certification levels
CERT_BASIC = "certified_driver"
CERT_PROFESSIONAL = "professional_driver"
CERT_ELITE = "elite_driver"

# Standard chapter completion questions (5 per chapter minimum)
CHAPTER_COMPLETION_QUESTIONS = {
    "chapter_1_welcome": {
        "title": "Welcome & Professional Identity",
        "passing_score": 70,
        "questions": [
            {
                "id": "ch1_q1",
                "category": CATEGORY_PSYCHOLOGY,
                "difficulty": DIFFICULTY_BASIC,
                "question": {
                    "en": "What is the primary difference between a 'driver' and a 'mobility professional'?",
                    "hi": "'ड्राइवर' और 'मोबिलिटी प्रोफेशनल' के बीच मुख्य अंतर क्या है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "The type of vehicle they drive"},
                        {"id": "b", "text": "Their mindset and commitment to excellence"},
                        {"id": "c", "text": "The number of hours they work"},
                        {"id": "d", "text": "Their salary level"}
                    ],
                    "hi": [
                        {"id": "a", "text": "वे किस प्रकार का वाहन चलाते हैं"},
                        {"id": "b", "text": "उनकी मानसिकता और उत्कृष्टता के प्रति प्रतिबद्धता"},
                        {"id": "c", "text": "वे कितने घंटे काम करते हैं"},
                        {"id": "d", "text": "उनका वेतन स्तर"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "A mobility professional differs from a driver in mindset - they see themselves as service providers committed to excellence, safety, and passenger satisfaction.",
                    "hi": "एक मोबिलिटी प्रोफेशनल मानसिकता में ड्राइवर से अलग होता है - वे खुद को उत्कृष्टता, सुरक्षा और यात्री संतुष्टि के लिए प्रतिबद्ध सेवा प्रदाता के रूप में देखते हैं।"
                },
                "psychology_insight": "This question assesses identity formation - a key psychological principle where self-perception drives behavior."
            },
            {
                "id": "ch1_q2",
                "category": CATEGORY_PSYCHOLOGY,
                "difficulty": DIFFICULTY_BASIC,
                "question": {
                    "en": "According to psychology, what happens when you adopt a professional identity?",
                    "hi": "मनोविज्ञान के अनुसार, जब आप एक पेशेवर पहचान अपनाते हैं तो क्या होता है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Nothing changes"},
                        {"id": "b", "text": "You automatically earn more money"},
                        {"id": "c", "text": "Your behavior naturally aligns with that identity"},
                        {"id": "d", "text": "Passengers treat you differently immediately"}
                    ]
                },
                "correct": "c",
                "explanation": {
                    "en": "Identity-behavior alignment is a proven psychological principle. When you see yourself as a professional, you naturally act professionally.",
                    "hi": "पहचान-व्यवहार संरेखण एक सिद्ध मनोवैज्ञानिक सिद्धांत है। जब आप खुद को एक पेशेवर के रूप में देखते हैं, तो आप स्वाभाविक रूप से पेशेवर तरीके से कार्य करते हैं।"
                }
            },
            {
                "id": "ch1_q3",
                "category": CATEGORY_PSYCHOLOGY,
                "difficulty": DIFFICULTY_INTERMEDIATE,
                "question": {
                    "en": "What is 'growth mindset' in the context of professional driving?",
                    "hi": "पेशेवर ड्राइविंग के संदर्भ में 'ग्रोथ माइंडसेट' क्या है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Believing your abilities are fixed and cannot change"},
                        {"id": "b", "text": "Believing you can improve through effort and learning"},
                        {"id": "c", "text": "Focusing only on earning more money"},
                        {"id": "d", "text": "Comparing yourself to other drivers"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "Growth mindset, coined by psychologist Carol Dweck, is the belief that abilities can be developed through dedication and hard work."
                }
            },
            {
                "id": "ch1_q4",
                "category": CATEGORY_CUSTOMER,
                "difficulty": DIFFICULTY_BASIC,
                "question": {
                    "en": "Why is the first 30 seconds of a ride called the 'Golden Window'?",
                    "hi": "राइड के पहले 30 सेकंड को 'गोल्डन विंडो' क्यों कहा जाता है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Because passengers decide their tip amount then"},
                        {"id": "b", "text": "Because first impressions are formed and rarely change"},
                        {"id": "c", "text": "Because the app tracks this time"},
                        {"id": "d", "text": "Because traffic is usually lighter"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "Psychological research shows first impressions form within seconds and are remarkably persistent. The Golden Window is your chance to set a positive tone."
                }
            },
            {
                "id": "ch1_q5",
                "category": CATEGORY_PSYCHOLOGY,
                "difficulty": DIFFICULTY_INTERMEDIATE,
                "question": {
                    "en": "What psychological principle explains why treating every ride as important leads to better overall performance?",
                    "hi": "कौन सा मनोवैज्ञानिक सिद्धांत बताता है कि हर राइड को महत्वपूर्ण मानने से समग्र प्रदर्शन बेहतर क्यों होता है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Habit formation - excellence becomes automatic"},
                        {"id": "b", "text": "Luck - good things happen to good people"},
                        {"id": "c", "text": "Coincidence - it's random"},
                        {"id": "d", "text": "Passenger preference - they request you more"}
                    ]
                },
                "correct": "a",
                "explanation": {
                    "en": "Habit formation psychology shows that consistent behavior becomes automatic. When you practice excellence on every ride, it becomes your default mode."
                }
            }
        ]
    },
    
    "chapter_2_safety": {
        "title": "Safety First - Guardian Mindset",
        "passing_score": 80,
        "questions": [
            {
                "id": "ch2_q1",
                "category": CATEGORY_SAFETY,
                "difficulty": DIFFICULTY_BASIC,
                "question": {
                    "en": "What is the 'Guardian Mindset' in defensive driving?",
                    "hi": "डिफेंसिव ड्राइविंग में 'गार्जियन माइंडसेट' क्या है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Driving aggressively to protect your lane"},
                        {"id": "b", "text": "Seeing yourself as responsible for everyone's safety in and around your vehicle"},
                        {"id": "c", "text": "Only focusing on your own safety"},
                        {"id": "d", "text": "Following traffic rules strictly"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "The Guardian Mindset means taking responsibility for the safety of your passengers, pedestrians, and other road users - not just yourself."
                }
            },
            {
                "id": "ch2_q2",
                "category": CATEGORY_CRISIS,
                "difficulty": DIFFICULTY_INTERMEDIATE,
                "question": {
                    "en": "What should you do FIRST if you witness an accident while driving?",
                    "hi": "ड्राइविंग करते समय यदि आप किसी दुर्घटना के गवाह बनते हैं तो आपको सबसे पहले क्या करना चाहिए?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Stop immediately in the middle of the road"},
                        {"id": "b", "text": "Safely pull over, then assess and call emergency services"},
                        {"id": "c", "text": "Continue driving - it's not your responsibility"},
                        {"id": "d", "text": "Take photos for social media"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "Safety first - pull over safely to avoid creating another accident, then assess the situation and call 108 (ambulance) or 100 (police) as needed."
                }
            },
            {
                "id": "ch2_q3",
                "category": CATEGORY_SAFETY,
                "difficulty": DIFFICULTY_BASIC,
                "question": {
                    "en": "What is the safe following distance in normal conditions?",
                    "hi": "सामान्य परिस्थितियों में सुरक्षित फॉलोइंग दूरी क्या है?"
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
                "explanation": {
                    "en": "The 3-second rule provides adequate reaction time. In rain or poor visibility, increase to 4-6 seconds."
                }
            },
            {
                "id": "ch2_q4",
                "category": CATEGORY_CRISIS,
                "difficulty": DIFFICULTY_ADVANCED,
                "question": {
                    "en": "If a passenger becomes unconscious during a ride, what is the correct sequence of actions?",
                    "hi": "यदि राइड के दौरान कोई यात्री बेहोश हो जाए, तो कार्यों का सही क्रम क्या है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Continue to destination, then call for help"},
                        {"id": "b", "text": "Pull over safely, check responsiveness, call 108, use in-app SOS"},
                        {"id": "c", "text": "Shake them vigorously to wake them up"},
                        {"id": "d", "text": "Drive directly to the nearest hospital"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "Stop safely first, check if they respond to voice/touch, call 108 immediately, and use the Navigate SOS feature which shares your location with emergency services."
                }
            },
            {
                "id": "ch2_q5",
                "category": CATEGORY_PSYCHOLOGY,
                "difficulty": DIFFICULTY_INTERMEDIATE,
                "question": {
                    "en": "Why do professional drivers avoid using mobile phones while driving, even with hands-free?",
                    "hi": "पेशेवर ड्राइवर ड्राइविंग करते समय हैंड्स-फ्री के साथ भी मोबाइल फोन का उपयोग क्यों नहीं करते?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "It's illegal"},
                        {"id": "b", "text": "Cognitive distraction reduces reaction time by 50%"},
                        {"id": "c", "text": "Passengers might complain"},
                        {"id": "d", "text": "It uses battery"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "Research shows that cognitive distraction from phone conversations (even hands-free) reduces reaction time by up to 50% - similar to drunk driving impairment."
                }
            }
        ]
    },
    
    "chapter_7_emotional_wellness": {
        "title": "Emotional Wellness & Stress Management",
        "passing_score": 75,
        "questions": [
            {
                "id": "ch7_q1",
                "category": CATEGORY_WELLNESS,
                "difficulty": DIFFICULTY_INTERMEDIATE,
                "question": {
                    "en": "What is the BREATHE technique used for?",
                    "hi": "BREATHE तकनीक का उपयोग किसके लिए किया जाता है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Improving fuel efficiency"},
                        {"id": "b", "text": "Managing stress and anger in difficult situations"},
                        {"id": "c", "text": "Communicating with passengers"},
                        {"id": "d", "text": "Navigating traffic"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "BREATHE is a stress management technique: Breathe deeply, Recognize the trigger, Evaluate options, Act calmly, Think positive, Handle professionally, Exit gracefully."
                }
            },
            {
                "id": "ch7_q2",
                "category": CATEGORY_PSYCHOLOGY,
                "difficulty": DIFFICULTY_ADVANCED,
                "question": {
                    "en": "When experiencing road rage from another driver, what psychological technique is most effective?",
                    "hi": "जब किसी अन्य ड्राइवर से रोड रेज का अनुभव हो, तो कौन सी मनोवैज्ञानिक तकनीक सबसे प्रभावी है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Respond aggressively to show strength"},
                        {"id": "b", "text": "Cognitive reframing - assume they have an emergency"},
                        {"id": "c", "text": "Ignore completely and suppress emotions"},
                        {"id": "d", "text": "Report them to police immediately"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "Cognitive reframing helps you interpret the situation differently. Assuming the aggressive driver has an emergency reduces your anger and keeps you calm."
                }
            },
            {
                "id": "ch7_q3",
                "category": CATEGORY_WELLNESS,
                "difficulty": DIFFICULTY_BASIC,
                "question": {
                    "en": "How many hours of sleep are recommended for safe driving?",
                    "hi": "सुरक्षित ड्राइविंग के लिए कितने घंटे की नींद की सिफारिश की जाती है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "4-5 hours"},
                        {"id": "b", "text": "5-6 hours"},
                        {"id": "c", "text": "7-8 hours"},
                        {"id": "d", "text": "9-10 hours"}
                    ]
                },
                "correct": "c",
                "explanation": {
                    "en": "7-8 hours of quality sleep is essential for alertness, reaction time, and decision-making while driving."
                }
            },
            {
                "id": "ch7_q4",
                "category": CATEGORY_PSYCHOLOGY,
                "difficulty": DIFFICULTY_INTERMEDIATE,
                "question": {
                    "en": "What is 'emotional labor' in the context of ride-hailing?",
                    "hi": "राइड-हेलिंग के संदर्भ में 'इमोशनल लेबर' क्या है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Physical tiredness from driving"},
                        {"id": "b", "text": "The effort of managing your emotions to provide good service"},
                        {"id": "c", "text": "Dealing with traffic stress"},
                        {"id": "d", "text": "Working long hours"}
                    ]
                },
                "correct": "b",
                "explanation": {
                    "en": "Emotional labor is the psychological effort required to manage your emotions and display appropriate feelings while serving passengers, regardless of how you actually feel."
                }
            },
            {
                "id": "ch7_q5",
                "category": CATEGORY_WELLNESS,
                "difficulty": DIFFICULTY_ADVANCED,
                "question": {
                    "en": "What are the warning signs that you need to take a break from driving?",
                    "hi": "कौन से चेतावनी संकेत हैं कि आपको ड्राइविंग से ब्रेक लेने की जरूरत है?"
                },
                "options": {
                    "en": [
                        {"id": "a", "text": "Frequent yawning, difficulty focusing, irritability"},
                        {"id": "b", "text": "Feeling hungry"},
                        {"id": "c", "text": "Low phone battery"},
                        {"id": "d", "text": "Heavy traffic"}
                    ]
                },
                "correct": "a",
                "explanation": {
                    "en": "Fatigue signs include frequent yawning, heavy eyelids, difficulty focusing, drifting lanes, and increased irritability. Stop and rest when you notice these."
                }
            }
        ]
    }
}
