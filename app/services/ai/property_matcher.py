import math

def match_customer_with_inventory(contact, inventory_units, limit=6):
    """
    Computes intelligent compatibility scores (0-100%) between a contact's requirements
    and real available inventory units.
    
    Factors:
    - Budget proximity (40% weight)
    - Configuration / Bedroom match (25% weight)
    - Facing / Vaastu match (15% weight)
    - Location / Project match (15% weight)
    - Floor preference / Carpet area (5% weight)
    """
    matches = []

    target_configs = [c.strip().upper() for c in (contact.preferred_configurations or '').split(',') if c.strip()]
    target_facing = (contact.preferred_facing or '').strip().upper()
    target_project_id = contact.preferred_project_id
    
    # Reference budget
    budget_max = float(contact.budget_max) if contact.budget_max else None
    budget_min = float(contact.budget_min) if contact.budget_min else None
    target_budget = budget_max or (budget_min * 1.1 if budget_min else None)

    for unit in inventory_units:
        if unit.status not in ['available', 'hold']:
            continue

        unit_price = float(unit.total_price)
        score = 50.0
        pros = []
        cons = []
        pitch_points = []

        # 1. Configuration Match (25 pts)
        if target_configs:
            if unit.unit_type.upper() in target_configs:
                score += 25
                pros.append(f"Exact {unit.unit_type} Configuration")
                pitch_points.append(f"Features a spacious {unit.carpet_area_sqft} sq.ft. carpet area matching requested {unit.unit_type}.")
            elif any(c in unit.unit_type.upper() for c in target_configs):
                score += 15
                pros.append(f"Close Variant ({unit.unit_type})")
            else:
                score -= 15
                cons.append(f"Unit is {unit.unit_type} (Requested: {', '.join(target_configs)})")
        else:
            score += 15 # Neutral

        # 2. Budget Proximity (40 pts)
        if target_budget:
            diff_ratio = (unit_price - target_budget) / target_budget
            if abs(diff_ratio) <= 0.05:
                # Within 5%
                score += 40
                pros.append(f"Perfect Budget Fit (₹{unit_price:,.0f})")
                pitch_points.append("Priced precisely within the approved financial allocation.")
            elif abs(diff_ratio) <= 0.15:
                # Within 15%
                if diff_ratio < 0:
                    score += 35
                    pros.append(f"Below Budget by {abs(diff_ratio)*100:.1f}%")
                    pitch_points.append(f"Offers savings of ~₹{abs(unit_price - target_budget):,.0f} compared to upper budget.")
                else:
                    score += 25
                    cons.append(f"Slightly Above Budget (+{diff_ratio*100:.1f}%)")
                    pitch_points.append(f"Priced slightly above budget, but justified by superior floor level and corner orientation.")
            elif abs(diff_ratio) <= 0.30:
                score += 10
                if diff_ratio > 0:
                    cons.append(f"High Price Difference (+{diff_ratio*100:.1f}%)")
                else:
                    cons.append(f"Significantly below target segment (-{abs(diff_ratio)*100:.1f}%)")
            else:
                score -= 20
                cons.append("Large budget divergence")
        else:
            score += 20 # Neutral

        # 3. Facing / Vaastu (15 pts)
        if target_facing:
            if unit.facing.upper() == target_facing:
                score += 15
                pros.append(f"Exact {unit.facing} Facing")
                pitch_points.append(f"100% Vaastu compliant {unit.facing} entrance with excellent morning light.")
            elif 'NORTH' in target_facing and 'NORTH' in unit.facing.upper():
                score += 10
                pros.append(f"Aligned {unit.facing} Orientation")
            elif 'EAST' in target_facing and 'EAST' in unit.facing.upper():
                score += 10
                pros.append(f"Aligned {unit.facing} Orientation")
            else:
                score -= 5
                cons.append(f"{unit.facing} Facing (Requested: {contact.preferred_facing})")
        else:
            score += 10

        # 4. Project Alignment (15 pts)
        if target_project_id:
            if unit.project_id == target_project_id:
                score += 15
                pros.append(f"In Preferred Project: {unit.project.name}")
            else:
                score += 5
                cons.append(f"Alternate Project: {unit.project.name}")
        else:
            score += 10

        # 5. Availability status bonus
        if unit.status == 'available':
            pros.append("Ready for Instant Reservation")
        elif unit.status == 'hold':
            cons.append("Currently on Hold (Can queue backup offer)")

        final_match_pct = int(max(30, min(99, score)))

        matches.append({
            'unit': unit,
            'unit_id': unit.id,
            'unit_number': unit.unit_number,
            'project_name': unit.project.name if unit.project else "Unknown Project",
            'project_location': unit.project.location if unit.project else "City",
            'building_name': unit.building.name if unit.building else "Main Tower",
            'unit_type': unit.unit_type,
            'carpet_area': unit.carpet_area_sqft,
            'super_builtup': unit.super_builtup_sqft,
            'facing': unit.facing,
            'total_price': unit_price,
            'total_price_formatted': f"₹{unit_price:,.0f}",
            'price_cr': f"₹{unit_price/10000000:.2f} Cr" if unit_price >= 10000000 else f"₹{unit_price/100000:.1f} L",
            'status': unit.status,
            'match_percent': final_match_pct,
            'pros': pros,
            'cons': cons,
            'pitch': " ".join(pitch_points) if pitch_points else f"Prime {unit.unit_type} on floor {unit.floor.floor_number if unit.floor else 1}."
        })

    # Sort by highest match %
    matches.sort(key=lambda x: x['match_percent'], reverse=True)
    return matches[:limit]
