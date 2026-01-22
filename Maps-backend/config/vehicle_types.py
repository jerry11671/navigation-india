"""
Navigate Platform - Complete Vehicle Types Configuration
45 Roadway Vehicle Types for Passenger and Logistics Services
"""

VEHICLE_TYPES = [
    # ==================== PASSENGER VEHICLES (25 types) ====================
    
    # Economy Segment
    {"id": "VT001", "name": "Auto Rickshaw", "category": "passenger", "segment": "economy", "base_fare": 25, "per_km": 6, "per_min": 1, "seats": 3, "icon": "auto_rickshaw", "description": "Three-wheeler for short city rides"},
    {"id": "VT002", "name": "E-Rickshaw", "category": "passenger", "segment": "economy", "base_fare": 20, "per_km": 5, "per_min": 0.8, "seats": 4, "icon": "e_rickshaw", "description": "Electric rickshaw for eco-friendly travel"},
    {"id": "VT003", "name": "Bike Taxi", "category": "passenger", "segment": "economy", "base_fare": 15, "per_km": 4, "per_min": 0.5, "seats": 1, "icon": "bike_taxi", "description": "Two-wheeler for quick solo rides"},
    {"id": "VT004", "name": "Mini Hatchback", "category": "passenger", "segment": "economy", "base_fare": 40, "per_km": 8, "per_min": 1.2, "seats": 4, "icon": "mini", "description": "Compact car like Alto, Kwid"},
    {"id": "VT005", "name": "Hatchback", "category": "passenger", "segment": "economy", "base_fare": 50, "per_km": 9, "per_min": 1.5, "seats": 4, "icon": "hatchback", "description": "Standard hatchback like Swift, i20"},
    
    # Standard Segment
    {"id": "VT006", "name": "Sedan", "category": "passenger", "segment": "standard", "base_fare": 80, "per_km": 12, "per_min": 2, "seats": 4, "icon": "sedan", "description": "Comfortable sedan like Dzire, Amaze"},
    {"id": "VT007", "name": "Compact SUV", "category": "passenger", "segment": "standard", "base_fare": 90, "per_km": 13, "per_min": 2.2, "seats": 5, "icon": "compact_suv", "description": "Compact SUV like Brezza, Venue"},
    {"id": "VT008", "name": "MUV", "category": "passenger", "segment": "standard", "base_fare": 100, "per_km": 14, "per_min": 2.5, "seats": 7, "icon": "muv", "description": "Multi-utility vehicle like Ertiga, Marazzo"},
    {"id": "VT009", "name": "SUV", "category": "passenger", "segment": "standard", "base_fare": 120, "per_km": 15, "per_min": 2.8, "seats": 5, "icon": "suv", "description": "Standard SUV like Creta, Seltos"},
    {"id": "VT010", "name": "Electric Car", "category": "passenger", "segment": "standard", "base_fare": 70, "per_km": 10, "per_min": 1.8, "seats": 4, "icon": "electric_car", "description": "Electric vehicle like Nexon EV, ZS EV"},
    
    # Premium Segment
    {"id": "VT011", "name": "Premium Sedan", "category": "passenger", "segment": "premium", "base_fare": 150, "per_km": 18, "per_min": 3, "seats": 4, "icon": "premium_sedan", "description": "Premium sedan like Civic, Elantra"},
    {"id": "VT012", "name": "Premium SUV", "category": "passenger", "segment": "premium", "base_fare": 180, "per_km": 22, "per_min": 3.5, "seats": 5, "icon": "premium_suv", "description": "Premium SUV like Fortuner, Endeavour"},
    {"id": "VT013", "name": "Luxury Sedan", "category": "passenger", "segment": "premium", "base_fare": 250, "per_km": 30, "per_min": 5, "seats": 4, "icon": "luxury_sedan", "description": "Luxury sedan like BMW 3, Mercedes C-Class"},
    {"id": "VT014", "name": "Luxury SUV", "category": "passenger", "segment": "premium", "base_fare": 300, "per_km": 35, "per_min": 6, "seats": 5, "icon": "luxury_suv", "description": "Luxury SUV like BMW X5, Mercedes GLE"},
    {"id": "VT015", "name": "Executive", "category": "passenger", "segment": "premium", "base_fare": 400, "per_km": 45, "per_min": 8, "seats": 4, "icon": "executive", "description": "Executive class like BMW 7, Mercedes S-Class"},
    
    # Specialty Passenger
    {"id": "VT016", "name": "Wheelchair Accessible", "category": "passenger", "segment": "specialty", "base_fare": 100, "per_km": 14, "per_min": 2.5, "seats": 4, "icon": "wheelchair_accessible", "description": "Vehicle with wheelchair ramp/lift"},
    {"id": "VT017", "name": "Women Only", "category": "passenger", "segment": "specialty", "base_fare": 60, "per_km": 10, "per_min": 1.8, "seats": 4, "icon": "women_only", "description": "Female driver for female passengers"},
    {"id": "VT018", "name": "Pet Friendly", "category": "passenger", "segment": "specialty", "base_fare": 70, "per_km": 11, "per_min": 2, "seats": 4, "icon": "pet_friendly", "description": "Vehicle allowing pets"},
    {"id": "VT019", "name": "XL (6-Seater)", "category": "passenger", "segment": "specialty", "base_fare": 130, "per_km": 16, "per_min": 3, "seats": 6, "icon": "xl_6", "description": "6-seater for groups like Innova"},
    {"id": "VT020", "name": "XL (7-Seater)", "category": "passenger", "segment": "specialty", "base_fare": 150, "per_km": 18, "per_min": 3.2, "seats": 7, "icon": "xl_7", "description": "7-seater for large groups"},
    
    # Outstation & Long Distance
    {"id": "VT021", "name": "Outstation Sedan", "category": "passenger", "segment": "outstation", "base_fare": 1500, "per_km": 12, "per_min": 0, "seats": 4, "icon": "outstation_sedan", "description": "Sedan for intercity travel"},
    {"id": "VT022", "name": "Outstation SUV", "category": "passenger", "segment": "outstation", "base_fare": 2000, "per_km": 16, "per_min": 0, "seats": 6, "icon": "outstation_suv", "description": "SUV for intercity travel"},
    {"id": "VT023", "name": "Tempo Traveller (12)", "category": "passenger", "segment": "outstation", "base_fare": 3000, "per_km": 22, "per_min": 0, "seats": 12, "icon": "tempo_12", "description": "12-seater for group travel"},
    {"id": "VT024", "name": "Tempo Traveller (17)", "category": "passenger", "segment": "outstation", "base_fare": 4000, "per_km": 28, "per_min": 0, "seats": 17, "icon": "tempo_17", "description": "17-seater for large groups"},
    {"id": "VT025", "name": "Mini Bus (25)", "category": "passenger", "segment": "outstation", "base_fare": 5000, "per_km": 35, "per_min": 0, "seats": 25, "icon": "mini_bus", "description": "25-seater mini bus"},
    
    # ==================== LOGISTICS VEHICLES (20 types) ====================
    
    # Two-Wheeler Delivery
    {"id": "VT026", "name": "Bike Courier", "category": "logistics", "segment": "two_wheeler", "base_fare": 30, "per_km": 5, "per_min": 0.5, "max_weight_kg": 10, "icon": "bike_courier", "description": "Motorcycle for small parcels"},
    {"id": "VT027", "name": "Scooter Delivery", "category": "logistics", "segment": "two_wheeler", "base_fare": 25, "per_km": 4, "per_min": 0.5, "max_weight_kg": 8, "icon": "scooter_delivery", "description": "Scooter for light deliveries"},
    {"id": "VT028", "name": "E-Bike Delivery", "category": "logistics", "segment": "two_wheeler", "base_fare": 20, "per_km": 3, "per_min": 0.4, "max_weight_kg": 15, "icon": "e_bike_delivery", "description": "Electric bike for eco deliveries"},
    
    # Three-Wheeler Cargo
    {"id": "VT029", "name": "Auto Cargo", "category": "logistics", "segment": "three_wheeler", "base_fare": 50, "per_km": 8, "per_min": 1, "max_weight_kg": 300, "icon": "auto_cargo", "description": "Cargo auto for medium loads"},
    {"id": "VT030", "name": "E-Cart", "category": "logistics", "segment": "three_wheeler", "base_fare": 40, "per_km": 6, "per_min": 0.8, "max_weight_kg": 200, "icon": "e_cart", "description": "Electric cargo cart"},
    {"id": "VT031", "name": "Tata Ace", "category": "logistics", "segment": "three_wheeler", "base_fare": 80, "per_km": 10, "per_min": 1.2, "max_weight_kg": 500, "icon": "tata_ace", "description": "Mini truck for local delivery"},
    
    # Light Commercial Vehicles
    {"id": "VT032", "name": "Pickup (1 Ton)", "category": "logistics", "segment": "lcv", "base_fare": 150, "per_km": 14, "per_min": 2, "max_weight_kg": 1000, "icon": "pickup_1ton", "description": "1-ton pickup truck"},
    {"id": "VT033", "name": "Pickup (1.5 Ton)", "category": "logistics", "segment": "lcv", "base_fare": 200, "per_km": 16, "per_min": 2.5, "max_weight_kg": 1500, "icon": "pickup_1.5ton", "description": "1.5-ton pickup truck"},
    {"id": "VT034", "name": "Closed Body Van", "category": "logistics", "segment": "lcv", "base_fare": 180, "per_km": 15, "per_min": 2.2, "max_weight_kg": 1200, "icon": "closed_van", "description": "Enclosed van for secure cargo"},
    {"id": "VT035", "name": "Refrigerated Van", "category": "logistics", "segment": "lcv", "base_fare": 250, "per_km": 20, "per_min": 3, "max_weight_kg": 1000, "icon": "reefer_van", "description": "Temperature-controlled van"},
    
    # Medium Commercial Vehicles
    {"id": "VT036", "name": "Eicher (3 Ton)", "category": "logistics", "segment": "mcv", "base_fare": 400, "per_km": 22, "per_min": 3.5, "max_weight_kg": 3000, "icon": "eicher_3ton", "description": "3-ton truck for bulk cargo"},
    {"id": "VT037", "name": "Truck (5 Ton)", "category": "logistics", "segment": "mcv", "base_fare": 600, "per_km": 28, "per_min": 4, "max_weight_kg": 5000, "icon": "truck_5ton", "description": "5-ton truck for heavy loads"},
    {"id": "VT038", "name": "Container (7 Ton)", "category": "logistics", "segment": "mcv", "base_fare": 800, "per_km": 32, "per_min": 5, "max_weight_kg": 7000, "icon": "container_7ton", "description": "7-ton container truck"},
    
    # Heavy Commercial Vehicles
    {"id": "VT039", "name": "Truck (10 Ton)", "category": "logistics", "segment": "hcv", "base_fare": 1200, "per_km": 38, "per_min": 6, "max_weight_kg": 10000, "icon": "truck_10ton", "description": "10-ton truck for industrial cargo"},
    {"id": "VT040", "name": "Truck (15 Ton)", "category": "logistics", "segment": "hcv", "base_fare": 1800, "per_km": 45, "per_min": 7, "max_weight_kg": 15000, "icon": "truck_15ton", "description": "15-ton truck for heavy industrial"},
    {"id": "VT041", "name": "Trailer (20 Ton)", "category": "logistics", "segment": "hcv", "base_fare": 2500, "per_km": 55, "per_min": 8, "max_weight_kg": 20000, "icon": "trailer_20ton", "description": "20-ton trailer for bulk transport"},
    {"id": "VT042", "name": "Container Trailer (40ft)", "category": "logistics", "segment": "hcv", "base_fare": 3500, "per_km": 65, "per_min": 10, "max_weight_kg": 25000, "icon": "container_40ft", "description": "40ft container for port logistics"},
    
    # Specialty Logistics
    {"id": "VT043", "name": "Flatbed Truck", "category": "logistics", "segment": "specialty", "base_fare": 1500, "per_km": 40, "per_min": 6, "max_weight_kg": 12000, "icon": "flatbed", "description": "Open flatbed for machinery/equipment"},
    {"id": "VT044", "name": "Tanker", "category": "logistics", "segment": "specialty", "base_fare": 2000, "per_km": 50, "per_min": 8, "max_weight_kg": 15000, "icon": "tanker", "description": "Liquid tanker for fuel/chemicals"},
    {"id": "VT045", "name": "Car Carrier", "category": "logistics", "segment": "specialty", "base_fare": 3000, "per_km": 60, "per_min": 10, "max_weight_kg": 18000, "icon": "car_carrier", "description": "Multi-car transport trailer"},
]

# Vehicle segments for UI grouping
VEHICLE_SEGMENTS = {
    "passenger": [
        {"id": "economy", "name": "Economy", "description": "Affordable rides for daily commute"},
        {"id": "standard", "name": "Standard", "description": "Comfortable rides for all occasions"},
        {"id": "premium", "name": "Premium", "description": "Luxury experience for special occasions"},
        {"id": "specialty", "name": "Specialty", "description": "Special needs and group travel"},
        {"id": "outstation", "name": "Outstation", "description": "Intercity and long-distance travel"},
    ],
    "logistics": [
        {"id": "two_wheeler", "name": "Two-Wheeler", "description": "Quick delivery for small parcels"},
        {"id": "three_wheeler", "name": "Three-Wheeler", "description": "Local delivery for medium loads"},
        {"id": "lcv", "name": "Light Commercial", "description": "1-2 ton capacity trucks"},
        {"id": "mcv", "name": "Medium Commercial", "description": "3-7 ton capacity trucks"},
        {"id": "hcv", "name": "Heavy Commercial", "description": "10+ ton capacity trucks"},
        {"id": "specialty", "name": "Specialty", "description": "Specialized transport vehicles"},
    ],
}

def get_vehicle_types(category: str = None, segment: str = None) -> list:
    """Get vehicle types filtered by category and/or segment."""
    result = VEHICLE_TYPES
    if category:
        result = [v for v in result if v["category"] == category]
    if segment:
        result = [v for v in result if v.get("segment") == segment]
    return result

def get_vehicle_by_id(vehicle_id: str) -> dict:
    """Get a specific vehicle type by ID."""
    for v in VEHICLE_TYPES:
        if v["id"] == vehicle_id:
            return v
    return None

def get_segments(category: str = None) -> dict:
    """Get vehicle segments, optionally filtered by category."""
    if category:
        return {category: VEHICLE_SEGMENTS.get(category, [])}
    return VEHICLE_SEGMENTS
