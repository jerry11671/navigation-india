"""
Navigate Driver Academy - Professional & Elite Certification Exams

Advanced certification exams for higher-tier driver certifications.
"""

# Professional Certification: 50 questions, 75% passing
PROFESSIONAL_CERTIFICATION_EXAM = {
    "id": "CERT_PRO_V1",
    "title": {"en": "Navigate Professional Driver Examination"},
    "requirements": {
        "modules_completed": 12,
        "minimum_hours": 30,
        "quiz_average": 75,
        "basic_cert_required": True
    },
    "exam_config": {
        "total_questions": 50,
        "passing_score": 75,
        "time_limit_minutes": 60
    },
    "advanced_psychology_questions": [
        {
            "id": "pro_psy_1",
            "question": {"en": "What is 'cognitive load theory' and why does it matter for drivers?"},
            "options": {"en": [
                {"id": "a", "text": "The brain has limited processing capacity - multitasking reduces driving performance"},
                {"id": "b", "text": "Heavy vehicles need more fuel"},
                {"id": "c", "text": "Passengers create physical load"},
                {"id": "d", "text": "Traffic creates stress"}
            ]},
            "correct": "a",
            "explanation": {"en": "Cognitive load theory explains why phone use, complex navigation, and passenger conversations can impair driving - the brain has limited processing capacity."}
        },
        {
            "id": "pro_psy_2",
            "question": {"en": "What is 'decision fatigue' and how does it affect evening drivers?"},
            "options": {"en": [
                {"id": "a", "text": "Physical tiredness from driving"},
                {"id": "b", "text": "Reduced decision quality after making many decisions throughout the day"},
                {"id": "c", "text": "Difficulty choosing routes"},
                {"id": "d", "text": "Passenger indecision"}
            ]},
            "correct": "b",
            "explanation": {"en": "Decision fatigue means our decision-making quality degrades after many decisions. Evening drivers should take breaks and simplify choices."}
        },
        {
            "id": "pro_psy_3",
            "question": {"en": "What is 'anchoring bias' in fare negotiations?"},
            "options": {"en": [
                {"id": "a", "text": "Passengers anchor their bags"},
                {"id": "b", "text": "The first number mentioned heavily influences final agreement"},
                {"id": "c", "text": "Drivers anchor at pickup points"},
                {"id": "d", "text": "GPS anchoring to satellites"}
            ]},
            "correct": "b",
            "explanation": {"en": "Anchoring bias means the first number mentioned becomes a reference point. Understanding this helps in fare discussions."}
        }
    ],
    "advanced_crisis_questions": [
        {
            "id": "pro_crisis_1",
            "question": {"en": "A passenger is having a severe allergic reaction (anaphylaxis). What are the signs and immediate actions?"},
            "options": {"en": [
                {"id": "a", "text": "Wait and see if it improves"},
                {"id": "b", "text": "Swelling, difficulty breathing, hives - call 108, ask about EpiPen, keep them calm"},
                {"id": "c", "text": "Give them water"},
                {"id": "d", "text": "Drive to pharmacy"}
            ]},
            "correct": "b",
            "explanation": {"en": "Anaphylaxis is life-threatening. Signs: swelling (face/throat), difficulty breathing, hives. Call 108 immediately, ask if they have an EpiPen, keep them calm and upright."}
        },
        {
            "id": "pro_crisis_2",
            "question": {"en": "You witness a hit-and-run accident. What information should you try to note?"},
            "options": {"en": [
                {"id": "a", "text": "Nothing - not your responsibility"},
                {"id": "b", "text": "Vehicle number, color, make, direction, time, your contact for witness"},
                {"id": "c", "text": "Only take photos"},
                {"id": "d", "text": "Chase the vehicle"}
            ]},
            "correct": "b",
            "explanation": {"en": "Note: vehicle registration number, color, make/model, direction fled, time, and provide your contact as a witness. Never chase - call 100."}
        },
        {
            "id": "pro_crisis_3",
            "question": {"en": "A female passenger reports she is being followed by another vehicle. What should you do?"},
            "options": {"en": [
                {"id": "a", "text": "Ignore it - probably coincidence"},
                {"id": "b", "text": "Drive to nearest police station, don't stop, use SOS, keep her informed"},
                {"id": "c", "text": "Confront the other vehicle"},
                {"id": "d", "text": "Speed up dangerously"}
            ]},
            "correct": "b",
            "explanation": {"en": "Take it seriously. Drive to the nearest police station or busy public area. Don't stop in isolated areas. Use in-app SOS. Keep the passenger informed and calm."}
        }
    ]
}

# Elite Certification: 75 questions, 80% passing
ELITE_CERTIFICATION_EXAM = {
    "id": "CERT_ELITE_V1",
    "title": {"en": "Navigate Elite Driver Examination"},
    "requirements": {
        "modules_completed": 16,
        "minimum_hours": 40,
        "quiz_average": 80,
        "professional_cert_required": True,
        "minimum_rides": 500,
        "minimum_rating": 4.8
    },
    "exam_config": {
        "total_questions": 75,
        "passing_score": 80,
        "time_limit_minutes": 90
    },
    "expert_psychology_questions": [
        {
            "id": "elite_psy_1",
            "question": {"en": "What is 'psychological safety' and how do elite drivers create it?"},
            "options": {"en": [
                {"id": "a", "text": "Locking all doors"},
                {"id": "b", "text": "Creating an environment where passengers feel comfortable expressing needs without judgment"},
                {"id": "c", "text": "Playing calming music"},
                {"id": "d", "text": "Driving slowly"}
            ]},
            "correct": "b",
            "explanation": {"en": "Psychological safety means passengers feel comfortable asking for AC adjustment, route changes, or expressing concerns without fear of negative reaction."}
        },
        {
            "id": "elite_psy_2",
            "question": {"en": "What is 'emotional intelligence' and why is it critical for elite drivers?"},
            "options": {"en": [
                {"id": "a", "text": "Being smart about money"},
                {"id": "b", "text": "Ability to recognize, understand, and manage your own and others' emotions"},
                {"id": "c", "text": "Knowing traffic patterns"},
                {"id": "d", "text": "Technical vehicle knowledge"}
            ]},
            "correct": "b",
            "explanation": {"en": "Emotional intelligence (EQ) enables elite drivers to read passenger moods, adapt communication style, manage stress, and create exceptional experiences."}
        }
    ],
    "expert_crisis_questions": [
        {
            "id": "elite_crisis_1",
            "question": {"en": "You're driving when an earthquake occurs. What is the correct response?"},
            "options": {"en": [
                {"id": "a", "text": "Speed up to escape the area"},
                {"id": "b", "text": "Pull over away from buildings/bridges, stay in vehicle, wait for shaking to stop"},
                {"id": "c", "text": "Stop under a bridge for shelter"},
                {"id": "d", "text": "Exit vehicle immediately"}
            ]},
            "correct": "b",
            "explanation": {"en": "Pull over away from buildings, overpasses, and power lines. Stay in the vehicle - it provides protection. Wait for shaking to stop before proceeding carefully."}
        },
        {
            "id": "elite_crisis_2",
            "question": {"en": "A passenger confides they are considering self-harm. How should you respond?"},
            "options": {"en": [
                {"id": "a", "text": "Ignore it - not your business"},
                {"id": "b", "text": "Listen without judgment, express concern, suggest professional help, offer to drive to hospital if willing"},
                {"id": "c", "text": "Tell them to cheer up"},
                {"id": "d", "text": "End the ride immediately"}
            ]},
            "correct": "b",
            "explanation": {"en": "Take it seriously. Listen compassionately, express genuine concern, don't minimize their feelings. Suggest professional help (iCall: 9152987821). Offer to drive to a hospital if they're willing."}
        }
    ]
}

# Certification validity and renewal
CERTIFICATION_POLICIES = {
    "validity_years": 2,
    "renewal_process": {
        "refresher_training_hours": 8,
        "renewal_exam_questions": 20,
        "renewal_passing_score": 70
    },
    "recognition": {
        "government_alignment": "Motor Vehicles Act 2019 compliant",
        "industry_standard": "Navigate India Driver Certification Standard (NIDCS)",
        "transferability": "Recognized across all Navigate partner platforms"
    }
}
