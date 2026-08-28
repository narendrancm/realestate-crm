import re
from datetime import datetime, timedelta

def parse_unstructured_enquiry(text):
    """
    Zero-Data-Entry NLP parser:
    Takes unstructured human communication (e.g. WhatsApp, email, voice call notes)
    and extracts structured entities: Configuration, Budget, Facing, Location, Site Visit, Contact Name.
    """
    if not text:
        return {}

    extracted = {
        "raw_text": text,
        "first_name": None,
        "last_name": None,
        "phone": None,
        "email": None,
        "configuration": None,
        "budget_min": None,
        "budget_max": None,
        "budget_display": None,
        "facing": None,
        "location": None,
        "site_visit_requested": False,
        "site_visit_time": None,
        "urgency": "warm",
        "confidence": 85,
        "extracted_tags": []
    }

    # 1. Extract Phone Number
    phone_match = re.search(r'(\+?91[\-\s]?)?[6-9]\d{9}', text)
    if phone_match:
        extracted["phone"] = phone_match.group(0)
        extracted["extracted_tags"].append(f"Phone: {extracted['phone']}")

    # 2. Extract Email
    email_match = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
    if email_match:
        extracted["email"] = email_match.group(0)
        extracted["extracted_tags"].append(f"Email: {extracted['email']}")

    # 3. Extract Configuration (BHK / Villa / Penthouse)
    bhk_match = re.search(r'([1-5])\s*(?:BHK|bhk|Bed|bedroom|Bedrooms)', text, re.IGNORECASE)
    if bhk_match:
        extracted["configuration"] = f"{bhk_match.group(1)}BHK"
        extracted["extracted_tags"].append(extracted["configuration"])
    elif re.search(r'penthouse', text, re.IGNORECASE):
        extracted["configuration"] = "Penthouse"
        extracted["extracted_tags"].append("Penthouse")
    elif re.search(r'villa', text, re.IGNORECASE):
        extracted["configuration"] = "Villa"
        extracted["extracted_tags"].append("Villa")

    # 4. Extract Budget (Lakhs / Crores / Figures)
    # Match patterns like: "75 lakh", "1.2 Cr", "80L - 90L", "around 1.5 crore", "85,00,000"
    cr_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:cr|crore|crores)', text, re.IGNORECASE)
    lakh_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:l|lac|lakh|lakhs)', text, re.IGNORECASE)
    range_lakh = re.search(r'(\d+)\s*(?:to|-)\s*(\d+)\s*(?:l|lac|lakh|lakhs)', text, re.IGNORECASE)
    range_cr = re.search(r'(\d+(?:\.\d+)?)\s*(?:to|-)\s*(\d+(?:\.\d+)?)\s*(?:cr|crore)', text, re.IGNORECASE)

    if range_cr:
        min_v = float(range_cr.group(1)) * 10000000
        max_v = float(range_cr.group(2)) * 10000000
        extracted["budget_min"] = min_v
        extracted["budget_max"] = max_v
        extracted["budget_display"] = f"₹{range_cr.group(1)} - ₹{range_cr.group(2)} Cr"
        extracted["extracted_tags"].append(f"Budget: {extracted['budget_display']}")
    elif range_lakh:
        min_v = float(range_lakh.group(1)) * 100000
        max_v = float(range_lakh.group(2)) * 100000
        extracted["budget_min"] = min_v
        extracted["budget_max"] = max_v
        extracted["budget_display"] = f"₹{range_lakh.group(1)}L - ₹{range_lakh.group(2)}L"
        extracted["extracted_tags"].append(f"Budget: {extracted['budget_display']}")
    elif cr_match:
        val = float(cr_match.group(1)) * 10000000
        extracted["budget_min"] = val * 0.8
        extracted["budget_max"] = val
        extracted["budget_display"] = f"₹{cr_match.group(1)} Cr"
        extracted["extracted_tags"].append(f"Budget: ~{extracted['budget_display']}")
    elif lakh_match:
        val = float(lakh_match.group(1)) * 100000
        extracted["budget_min"] = val * 0.8
        extracted["budget_max"] = val
        extracted["budget_display"] = f"₹{lakh_match.group(1)} Lakh"
        extracted["extracted_tags"].append(f"Budget: ~{extracted['budget_display']}")

    # 5. Extract Facing / Vaastu
    facing_match = re.search(r'\b(east|west|north|south|north-east|north-west|south-east|south-west)\b(?:\s*facing)?', text, re.IGNORECASE)
    if facing_match:
        extracted["facing"] = facing_match.group(1).title()
        extracted["extracted_tags"].append(f"Facing: {extracted['facing']}")

    # 6. Extract Location / City
    locations = ['Chennai', 'Bengaluru', 'Bangalore', 'Mumbai', 'Hyderabad', 'Pune', 'Delhi', 'Gurgaon', 'Noida', 'Kolkata', 'Kanyakumari', 'OMR', 'ECR', 'Whitefield', 'Gachibowli', 'Bandra', 'Koramangala', 'Anna Nagar', 'Velachery']
    for loc in locations:
        if re.search(rf'\b{loc}\b', text, re.IGNORECASE):
            extracted["location"] = loc
            extracted["extracted_tags"].append(f"Location: {loc}")
            break

    # 7. Extract Site Visit Intent & Date
    if re.search(r'\b(visit|site visit|showing|tour|see the property|coming on)\b', text, re.IGNORECASE):
        extracted["site_visit_requested"] = True
        
        # Check day references
        now = datetime.utcnow()
        days_map = {'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3, 'friday': 4, 'saturday': 5, 'sunday': 6}
        for day_name, day_idx in days_map.items():
            if day_name in text.lower():
                current_day = now.weekday()
                days_ahead = (day_idx - current_day) % 7
                if days_ahead == 0:
                    days_ahead = 7
                target_date = now + timedelta(days=days_ahead)
                extracted["site_visit_time"] = target_date.strftime("%Y-%m-%d 15:00")
                extracted["extracted_tags"].append(f"Visit: {day_name.title()} (Estimated)")
                break

        if not extracted["site_visit_time"]:
            if 'tomorrow' in text.lower():
                extracted["site_visit_time"] = (now + timedelta(days=1)).strftime("%Y-%m-%d 11:00")
                extracted["extracted_tags"].append("Visit: Tomorrow")
            elif 'today' in text.lower():
                extracted["site_visit_time"] = now.strftime("%Y-%m-%d 16:00")
                extracted["extracted_tags"].append("Visit: Today")

    # 8. Urgency Assessment
    if re.search(r'\b(urgent|immediate|ready to move|ready-to-move|fast|this week|token|advance)\b', text, re.IGNORECASE):
        extracted["urgency"] = "hot"
        extracted["extracted_tags"].append("High Urgency")
    
    # 9. Extract Name if format like "Name: John Doe" or "From: Rahul Kumar"
    name_match = re.search(r'(?:Name|From|I am|This is|Client)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)', text)
    if name_match:
        full_n = name_match.group(1).strip()
        parts = full_n.split()
        extracted["first_name"] = parts[0]
        extracted["last_name"] = parts[1] if len(parts) > 1 else "Lead"
        extracted["extracted_tags"].append(f"Name: {full_n}")

    # Compute overall confidence
    detected_count = sum(1 for k in ['configuration', 'budget_display', 'facing', 'location', 'phone', 'site_visit_time'] if extracted.get(k))
    extracted["confidence"] = min(98, 60 + (detected_count * 8))

    return extracted
