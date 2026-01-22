"""
Navigate Driver Academy - Certification Examination System

Industry-standard certification exams designed to become the gold standard
for ride-hailing driver certification in India.

Exam Structure:
- Basic Certification: 30 questions, 70% passing, 45 minutes
- Professional Certification: 50 questions, 75% passing, 60 minutes  
- Elite Certification: 75 questions, 80% passing, 90 minutes

Focus Areas:
1. Driver Psychology & Mindset (25%)
2. Crisis Management & Emergency Response (25%)
3. Safety & Defensive Driving (20%)
4. Customer Service Excellence (15%)
5. Legal & Regulatory Compliance (15%)
"""

EXAM_METADATA = {
    "version": "1.0",
    "standard": "NAVIGATE_INDIA_DRIVER_CERT_2024",
    "regulatory_alignment": [
        "Motor Vehicles Act 2019",
        "Central Motor Vehicle Rules",
        "State Transport Authority Guidelines"
    ],
    "validity_years": 2,
    "renewal_requirements": {
        "refresher_hours": 8,
        "practical_assessment": False,
        "background_check": True
    }
}

# ============================================================================
# BASIC CERTIFICATION EXAM (Certified Driver)
# ============================================================================
BASIC_CERTIFICATION_EXAM = {
    "id": "CERT_BASIC_V1",
    "title": {
        "en": "Navigate Certified Driver Examination",
        "hi": "Navigate प्रमाणित ड्राइवर परीक्षा"
    },
    "description": {
        "en": "Foundation certification demonstrating core competencies in safety, customer service, and professional conduct.",
        "hi": "सुरक्षा, ग्राहक सेवा और पेशेवर आचरण में मूल दक्षताओं को प्रदर्शित करने वाला बुनियादी प्रमाणन।"
    },
    "requirements": {
        "modules_completed": 8,
        "minimum_hours": 20,
        "quiz_average": 70
    },
    "exam_config": {
        "total_questions": 30,
        "passing_score": 70,
        "time_limit_minutes": 45,
        "question_distribution": {
            "psychology": 7,
            "crisis": 7,
            "safety": 6,
            "customer": 5,
            "legal": 5
        }
    },
    "questions": [
        # PSYCHOLOGY SECTION (7 questions)
        {
            "id": "basic_psy_1",
            "section": "psychology",
            "question": {
                "en": "A passenger gives you a 3-star rating without explanation. What is the psychologically healthy response?",
                "hi": "एक यात्री बिना स्पष्टीकरण के आपको 3-स्टार रेटिंग देता है। मनोवैज्ञानिक रूप से स्वस्थ प्रतिक्रिया क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Feel angry and blame the passenger"},
                    {"id": "b", "text": "Reflect on the ride, learn if possible, then move on"},
                    {"id": "c", "text": "Stop driving for the day"},
                    {"id": "d", "text": "Complain to customer support"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Healthy response involves brief reflection without rumination, learning what you can, and maintaining emotional equilibrium."
            }
        },
        {
            "id": "basic_psy_2",
            "section": "psychology",
            "question": {
                "en": "What psychological phenomenon explains why drivers who start their day positively tend to earn more?",
                "hi": "कौन सी मनोवैज्ञानिक घटना बताती है कि जो ड्राइवर अपना दिन सकारात्मक रूप से शुरू करते हैं वे अधिक कमाते हैं?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Luck"},
                    {"id": "b", "text": "Emotional contagion - positivity spreads to passengers"},
                    {"id": "c", "text": "Better traffic in the morning"},
                    {"id": "d", "text": "App algorithm preference"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Emotional contagion is the phenomenon where emotions spread from person to person. Positive drivers create positive experiences, leading to better ratings and tips."
            }
        },
        {
            "id": "basic_psy_3",
            "section": "psychology",
            "question": {
                "en": "What is 'confirmation bias' and how does it affect drivers?",
                "hi": "'कन्फर्मेशन बायस' क्या है और यह ड्राइवरों को कैसे प्रभावित करता है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Tendency to notice only information that confirms existing beliefs"},
                    {"id": "b", "text": "Confirming passenger identity"},
                    {"id": "c", "text": "Verifying route accuracy"},
                    {"id": "d", "text": "Checking vehicle documents"}
                ]
            },
            "correct": "a",
            "explanation": {
                "en": "Confirmation bias makes drivers notice only bad passengers if they believe 'all passengers are difficult', creating a negative cycle. Awareness helps break this."
            }
        },
        {
            "id": "basic_psy_4",
            "section": "psychology",
            "question": {
                "en": "Why is it important to take short breaks every 2-3 hours of driving?",
                "hi": "हर 2-3 घंटे ड्राइविंग के बाद छोटे ब्रेक लेना क्यों महत्वपूर्ण है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "To check social media"},
                    {"id": "b", "text": "To prevent cognitive fatigue and maintain alertness"},
                    {"id": "c", "text": "To save fuel"},
                    {"id": "d", "text": "App requires it"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Cognitive fatigue reduces reaction time, decision-making ability, and emotional regulation. Regular breaks restore mental resources."
            }
        },
        {
            "id": "basic_psy_5",
            "section": "psychology",
            "question": {
                "en": "A passenger is rude to you. According to psychology, what is the best interpretation?",
                "hi": "एक यात्री आपके साथ असभ्य है। मनोविज्ञान के अनुसार, सबसे अच्छी व्याख्या क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "They are a bad person"},
                    {"id": "b", "text": "They may be stressed about something unrelated to you"},
                    {"id": "c", "text": "You did something wrong"},
                    {"id": "d", "text": "All passengers are like this"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Attribution theory suggests we should consider situational factors. The passenger may be stressed about work, family, or health - not you personally."
            }
        },
        {
            "id": "basic_psy_6",
            "section": "psychology",
            "question": {
                "en": "What is the 'peak-end rule' in passenger experience?",
                "hi": "यात्री अनुभव में 'पीक-एंड रूल' क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Passengers remember peak traffic times"},
                    {"id": "b", "text": "Passengers judge experiences by the peak moment and the ending"},
                    {"id": "c", "text": "Peak hours have more passengers"},
                    {"id": "d", "text": "End of day is most profitable"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "The peak-end rule (Kahneman) shows people remember the most intense moment and the ending. End every ride positively for better ratings."
            }
        },
        {
            "id": "basic_psy_7",
            "section": "psychology",
            "question": {
                "en": "What does 'emotional regulation' mean for professional drivers?",
                "hi": "पेशेवर ड्राइवरों के लिए 'इमोशनल रेगुलेशन' का क्या मतलब है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Suppressing all emotions"},
                    {"id": "b", "text": "Managing emotions to respond appropriately in all situations"},
                    {"id": "c", "text": "Never getting angry"},
                    {"id": "d", "text": "Always being happy"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Emotional regulation is not suppression but the ability to manage emotions so you can respond professionally regardless of how you feel internally."
            }
        },
        
        # CRISIS MANAGEMENT SECTION (7 questions)
        {
            "id": "basic_crisis_1",
            "section": "crisis",
            "question": {
                "en": "What is the FIRST action if your vehicle catches fire while driving?",
                "hi": "ड्राइविंग करते समय यदि आपके वाहन में आग लग जाए तो पहला कदम क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Try to extinguish the fire immediately"},
                    {"id": "b", "text": "Pull over safely, turn off engine, evacuate passengers"},
                    {"id": "c", "text": "Call the fire department while driving"},
                    {"id": "d", "text": "Drive faster to reach a fire station"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Safety first: Pull over away from traffic, turn off the engine to stop fuel flow, evacuate everyone to a safe distance, then call 101."
            }
        },
        {
            "id": "basic_crisis_2",
            "section": "crisis",
            "question": {
                "en": "A passenger appears to be having a heart attack. What are the symptoms to look for?",
                "hi": "एक यात्री को दिल का दौरा पड़ता दिख रहा है। किन लक्षणों को देखना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Chest pain, shortness of breath, sweating, pain in left arm"},
                    {"id": "b", "text": "Headache and fever"},
                    {"id": "c", "text": "Stomach pain only"},
                    {"id": "d", "text": "Coughing and sneezing"}
                ]
            },
            "correct": "a",
            "explanation": {
                "en": "Heart attack symptoms include chest pain/pressure, shortness of breath, sweating, nausea, and pain radiating to left arm or jaw. Call 108 immediately."
            }
        },
        {
            "id": "basic_crisis_3",
            "section": "crisis",
            "question": {
                "en": "If a passenger becomes aggressive and threatens you, what should you do?",
                "hi": "यदि कोई यात्री आक्रामक हो जाए और आपको धमकाए, तो आपको क्या करना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Argue back to defend yourself"},
                    {"id": "b", "text": "Stay calm, pull over safely, ask them to exit, use SOS if needed"},
                    {"id": "c", "text": "Speed up to reach destination faster"},
                    {"id": "d", "text": "Ignore them completely"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "De-escalation is key. Stay calm, don't argue, pull over in a safe public area, politely ask them to exit, and use the in-app SOS if you feel threatened."
            }
        },
        {
            "id": "basic_crisis_4",
            "section": "crisis",
            "question": {
                "en": "What is the emergency number for ambulance services in India?",
                "hi": "भारत में एम्बुलेंस सेवाओं के लिए आपातकालीन नंबर क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "100"},
                    {"id": "b", "text": "101"},
                    {"id": "c", "text": "108"},
                    {"id": "d", "text": "112"}
                ]
            },
            "correct": "c",
            "explanation": {
                "en": "108 is the national ambulance emergency number. 100 is police, 101 is fire, and 112 is the unified emergency number."
            }
        },
        {
            "id": "basic_crisis_5",
            "section": "crisis",
            "question": {
                "en": "During heavy flooding, what is the safe action?",
                "hi": "भारी बाढ़ के दौरान, सुरक्षित कार्रवाई क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Drive through slowly"},
                    {"id": "b", "text": "Never enter water deeper than half your wheel height"},
                    {"id": "c", "text": "Speed through to avoid stalling"},
                    {"id": "d", "text": "Follow other vehicles"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Never drive through water deeper than half your wheel height. Water can stall engines, hide hazards, and sweep vehicles away. Turn around, don't drown."
            }
        },
        {
            "id": "basic_crisis_6",
            "section": "crisis",
            "question": {
                "en": "If you suspect a passenger is involved in illegal activity, what should you do?",
                "hi": "यदि आपको संदेह है कि कोई यात्री अवैध गतिविधि में शामिल है, तो आपको क्या करना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Confront them directly"},
                    {"id": "b", "text": "Complete the ride normally, then report through the app"},
                    {"id": "c", "text": "Take photos of them"},
                    {"id": "d", "text": "Post about it on social media"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Don't put yourself at risk. Complete the ride if safe, note details, and report through the app or to police. Your safety comes first."
            }
        },
        {
            "id": "basic_crisis_7",
            "section": "crisis",
            "question": {
                "en": "What should you do if your brakes fail while driving?",
                "hi": "ड्राइविंग करते समय यदि आपके ब्रेक फेल हो जाएं तो आपको क्या करना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Turn off the engine immediately"},
                    {"id": "b", "text": "Pump brakes, downshift, use handbrake gradually, find safe area"},
                    {"id": "c", "text": "Jump out of the vehicle"},
                    {"id": "d", "text": "Honk continuously"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Pump the brake pedal rapidly, downshift to use engine braking, apply handbrake gradually (not suddenly), steer to a safe area, use friction if needed."
            }
        },
        
        # SAFETY SECTION (6 questions)
        {
            "id": "basic_safety_1",
            "section": "safety",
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
            "explanation": {
                "en": "Commercial drivers in India have zero tolerance for alcohol. Any detectable alcohol can result in license suspension and criminal charges."
            }
        },
        {
            "id": "basic_safety_2",
            "section": "safety",
            "question": {
                "en": "When should you use hazard lights?",
                "hi": "हैज़र्ड लाइट्स का उपयोग कब करना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "When parked illegally"},
                    {"id": "b", "text": "When your vehicle is stationary and creating a hazard"},
                    {"id": "c", "text": "In heavy rain while driving"},
                    {"id": "d", "text": "To thank other drivers"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Hazard lights should only be used when your vehicle is stationary and creating a potential hazard. Using them while driving is illegal and confusing."
            }
        },
        {
            "id": "basic_safety_3",
            "section": "safety",
            "question": {
                "en": "What is the correct action at a yellow traffic light?",
                "hi": "पीली ट्रैफिक लाइट पर सही कार्रवाई क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Speed up to cross before red"},
                    {"id": "b", "text": "Stop if safe to do so"},
                    {"id": "c", "text": "Ignore it"},
                    {"id": "d", "text": "Honk and proceed"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Yellow means prepare to stop. Stop if you can do so safely. Only proceed if stopping would be dangerous."
            }
        },
        {
            "id": "basic_safety_4",
            "section": "safety",
            "question": {
                "en": "What is the minimum tread depth required for safe tires?",
                "hi": "सुरक्षित टायरों के लिए न्यूनतम ट्रेड डेप्थ कितनी होनी चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "1mm"},
                    {"id": "b", "text": "1.6mm"},
                    {"id": "c", "text": "3mm"},
                    {"id": "d", "text": "5mm"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Legal minimum tread depth is 1.6mm. Below this, tires cannot disperse water effectively, increasing aquaplaning risk."
            }
        },
        {
            "id": "basic_safety_5",
            "section": "safety",
            "question": {
                "en": "Who is responsible for ensuring passengers wear seatbelts?",
                "hi": "यात्रियों द्वारा सीटबेल्ट पहनना सुनिश्चित करने की जिम्मेदारी किसकी है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Only the passenger"},
                    {"id": "b", "text": "The driver"},
                    {"id": "c", "text": "The vehicle owner"},
                    {"id": "d", "text": "The app company"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Under Indian law, the driver is responsible for ensuring all passengers wear seatbelts. Politely request passengers to buckle up."
            }
        },
        {
            "id": "basic_safety_6",
            "section": "safety",
            "question": {
                "en": "What should you check before starting your vehicle each day?",
                "hi": "हर दिन अपना वाहन शुरू करने से पहले आपको क्या जांचना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Only fuel level"},
                    {"id": "b", "text": "Tires, lights, mirrors, oil, coolant, brakes"},
                    {"id": "c", "text": "Only the app is working"},
                    {"id": "d", "text": "Nothing - modern cars don't need checks"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Daily pre-trip inspection should include tires, all lights, mirrors, fluid levels (oil, coolant, washer), and brake function."
            }
        },
        
        # CUSTOMER SERVICE SECTION (5 questions)
        {
            "id": "basic_cust_1",
            "section": "customer",
            "question": {
                "en": "What is the GREET protocol?",
                "hi": "GREET प्रोटोकॉल क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "A way to calculate fares"},
                    {"id": "b", "text": "Greet warmly, Respect preferences, Ensure comfort, Engage appropriately, Thank sincerely"},
                    {"id": "c", "text": "A navigation technique"},
                    {"id": "d", "text": "A vehicle maintenance schedule"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "GREET: Greet warmly, Respect preferences, Ensure comfort, Engage appropriately, Thank sincerely - the foundation of excellent passenger service."
            }
        },
        {
            "id": "basic_cust_2",
            "section": "customer",
            "question": {
                "en": "A passenger complains about the route you took. What is the best response?",
                "hi": "एक यात्री आपके द्वारा लिए गए रास्ते के बारे में शिकायत करता है। सबसे अच्छी प्रतिक्रिया क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Argue that your route was correct"},
                    {"id": "b", "text": "Acknowledge their concern, explain your reasoning, offer to adjust"},
                    {"id": "c", "text": "Ignore the complaint"},
                    {"id": "d", "text": "Blame the GPS"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Acknowledge their perspective, calmly explain why you chose that route (traffic, construction), and offer to take their preferred route if they wish."
            }
        },
        {
            "id": "basic_cust_3",
            "section": "customer",
            "question": {
                "en": "How should you handle a passenger who wants to make multiple stops?",
                "hi": "ऐसे यात्री को कैसे संभालें जो कई जगह रुकना चाहता है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Refuse - it's not allowed"},
                    {"id": "b", "text": "Agree, ensure stops are added in app, wait patiently"},
                    {"id": "c", "text": "Charge extra cash"},
                    {"id": "d", "text": "Complete only the first destination"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Multiple stops are allowed. Ensure they're added in the app for proper fare calculation. Wait patiently at each stop within reasonable time limits."
            }
        },
        {
            "id": "basic_cust_4",
            "section": "customer",
            "question": {
                "en": "What should you do if a passenger leaves an item in your vehicle?",
                "hi": "यदि कोई यात्री आपके वाहन में कोई सामान छोड़ देता है तो आपको क्या करना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Keep it as a tip"},
                    {"id": "b", "text": "Report through the app, try to return it, keep it safe"},
                    {"id": "c", "text": "Throw it away"},
                    {"id": "d", "text": "Sell it online"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Report lost items through the app immediately. The app can connect you with the passenger. Keep items safe and return them honestly."
            }
        },
        {
            "id": "basic_cust_5",
            "section": "customer",
            "question": {
                "en": "A passenger asks you to break traffic rules to save time. What should you do?",
                "hi": "एक यात्री आपसे समय बचाने के लिए ट्रैफिक नियम तोड़ने के लिए कहता है। आपको क्या करना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Do it to keep them happy"},
                    {"id": "b", "text": "Politely refuse, explain safety is your priority"},
                    {"id": "c", "text": "Do it but charge extra"},
                    {"id": "d", "text": "End the ride immediately"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Never break traffic rules. Politely explain that safety is your top priority and you cannot risk their safety or your license."
            }
        },
        
        # LEGAL SECTION (5 questions)
        {
            "id": "basic_legal_1",
            "section": "legal",
            "question": {
                "en": "What documents must a commercial driver carry at all times?",
                "hi": "एक वाणिज्यिक ड्राइवर को हमेशा कौन से दस्तावेज रखने चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Only driving license"},
                    {"id": "b", "text": "License, RC, Insurance, Permit, Fitness Certificate, PAN/Aadhaar"},
                    {"id": "c", "text": "Only vehicle papers"},
                    {"id": "d", "text": "Only insurance"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Commercial drivers must carry: Valid DL, Vehicle RC, Insurance, Commercial Permit, Fitness Certificate, and identity proof (PAN/Aadhaar)."
            }
        },
        {
            "id": "basic_legal_2",
            "section": "legal",
            "question": {
                "en": "What is the fine for using a mobile phone while driving?",
                "hi": "ड्राइविंग करते समय मोबाइल फोन का उपयोग करने पर जुर्माना क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "₹500"},
                    {"id": "b", "text": "₹1,000"},
                    {"id": "c", "text": "₹1,500"},
                    {"id": "d", "text": "₹5,000"}
                ]
            },
            "correct": "c",
            "explanation": {
                "en": "Under the Motor Vehicles Act, using a mobile phone while driving attracts a fine of ₹1,500 for the first offense."
            }
        },
        {
            "id": "basic_legal_3",
            "section": "legal",
            "question": {
                "en": "Can you refuse a ride based on the passenger's caste, religion, or gender?",
                "hi": "क्या आप यात्री की जाति, धर्म या लिंग के आधार पर राइड मना कर सकते हैं?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Yes, it's your choice"},
                    {"id": "b", "text": "No, it's illegal discrimination"},
                    {"id": "c", "text": "Only for safety reasons"},
                    {"id": "d", "text": "Only during night hours"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Discrimination based on caste, religion, gender, or any protected characteristic is illegal and against Navigate's policies. You can only refuse for legitimate safety reasons."
            }
        },
        {
            "id": "basic_legal_4",
            "section": "legal",
            "question": {
                "en": "What should you do if a police officer asks for your documents?",
                "hi": "यदि कोई पुलिस अधिकारी आपके दस्तावेज मांगे तो आपको क्या करना चाहिए?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "Refuse and drive away"},
                    {"id": "b", "text": "Cooperate, show documents, remain calm and respectful"},
                    {"id": "c", "text": "Argue about your rights"},
                    {"id": "d", "text": "Offer money to avoid checking"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Always cooperate with law enforcement. Show your documents, remain calm and respectful. If you believe there's an issue, address it through proper channels later."
            }
        },
        {
            "id": "basic_legal_5",
            "section": "legal",
            "question": {
                "en": "What is the penalty for drunk driving for commercial drivers?",
                "hi": "वाणिज्यिक ड्राइवरों के लिए नशे में ड्राइविंग का दंड क्या है?"
            },
            "options": {
                "en": [
                    {"id": "a", "text": "₹2,000 fine only"},
                    {"id": "b", "text": "₹10,000 fine and/or 6 months imprisonment, license suspension"},
                    {"id": "c", "text": "Warning only"},
                    {"id": "d", "text": "₹500 fine"}
                ]
            },
            "correct": "b",
            "explanation": {
                "en": "Drunk driving for commercial drivers can result in ₹10,000+ fine, up to 6 months imprisonment, and license suspension. Repeat offenses have harsher penalties."
            }
        }
    ]
}
