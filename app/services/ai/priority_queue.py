from datetime import datetime, timedelta

def compute_lead_priority_score(contact, site_visits, deals, tasks):
    """
    Computes deterministic AI priority score (0-100) and actionable signals for a contact.
    """
    score = 50 # Baseline
    signals = []
    recommended_action = "Follow Up Call"
    why = "Standard lead nurture cycle."
    confidence = 75

    now = datetime.utcnow()

    # 1. Temperature Vector
    if contact.temperature == 'hot':
        score += 20
        signals.append("High Intent (Hot Lead)")
    elif contact.temperature == 'cold':
        score -= 15
        signals.append("Low Intent (Cold Lead)")

    # 2. Lifecycle Stage Weight
    if contact.lifecycle_stage == 'site_visit_completed':
        score += 25
        signals.append("Site Visit Completed")
    elif contact.lifecycle_stage == 'negotiation':
        score += 30
        signals.append("Active Price Negotiation")
    elif contact.lifecycle_stage == 'qualified':
        score += 15
        signals.append("Budget & Requirements Qualified")
    elif contact.lifecycle_stage == 'new':
        score += 10
        signals.append("New Inbound Lead")
    elif contact.lifecycle_stage in ['won', 'lost']:
        return 0, "Archived", "Lead lifecycle closed", signals, 95

    # 3. Recency & Inactivity Decay
    if contact.last_contacted_at:
        hours_since = (now - contact.last_contacted_at).total_seconds() / 3600
        if hours_since > 72:
            score += 15 # Urgency: slipping away
            signals.append(f"No Contact in {int(hours_since)} Hours (Urgent)")
            why = f"High-value prospect has not been contacted for {int(hours_since // 24)} days. Immediate outreach recommended to prevent churn."
        elif hours_since < 12:
            score -= 5 # Recently contacted
    else:
        # Never contacted
        score += 20
        signals.append("Never Contacted (First Response Pending)")
        why = "New lead waiting for first contact. Quick response increases conversion by 300%."
        recommended_action = "FIRST CALL NOW"

    # 4. Site Visit Signals
    recent_visits = [v for v in site_visits if v.contact_id == contact.id]
    if recent_visits:
        latest_visit = recent_visits[0]
        if latest_visit.status == 'completed':
            if latest_visit.interest_level and latest_visit.interest_level >= 4:
                score += 20
                signals.append(f"High Interest Rating: {latest_visit.interest_level}/5")
                why = f"Client rated site visit {latest_visit.interest_level}/5 stars. Prime opportunity to close deal room."
                recommended_action = "CALL NOW — CLOSE OFFER"
                confidence = 94
            elif latest_visit.budget_reaction == 'expensive':
                signals.append("Budget Pushback Flagged")
                why = "Client showed high interest but flagged pricing concern. Recommend presenting flexible milestone payment plan."
                recommended_action = "PROPOSE FLEXI-PAYMENT PLAN"
                confidence = 88
        elif latest_visit.status == 'scheduled':
            if latest_visit.scheduled_at <= now + timedelta(hours=24):
                signals.append(f"Site Visit Tomorrow at {latest_visit.scheduled_at.strftime('%I:%M %p')}")
                why = "Upcoming site visit in <24 hours. Confirm attendance and coordinate logistics."
                recommended_action = "CONFIRM SITE VISIT CAB & TIMING"
                confidence = 92

    # 5. Overdue Task Signals
    contact_tasks = [t for t in tasks if t.related_contact_id == contact.id and t.status == 'pending']
    overdue_tasks = [t for t in contact_tasks if t.due_date and t.due_date < now]
    if overdue_tasks:
        score += 15
        signals.append(f"{len(overdue_tasks)} Overdue Task(s)")
        why = f"You have {len(overdue_tasks)} overdue follow-up task(s) on this record."

    # Clamp score
    final_score = max(5, min(99, score))
    
    # Generate action text if not set
    if recommended_action == "Follow Up Call":
        if final_score >= 85:
            recommended_action = "CALL IMMEDIATELY"
        elif final_score >= 70:
            recommended_action = "SCHEDULE PROPERTY SHOWING"
        elif contact.preferred_project:
            recommended_action = f"SEND {contact.preferred_project.name} BROCHURE"

    return final_score, recommended_action, why, signals, confidence

def get_priority_action_queue(contacts, site_visits, deals, tasks, limit=8):
    """
    Generates the 'WHAT SHOULD I DO NOW?' prioritized daily sales action queue.
    """
    action_items = []
    for c in contacts:
        if c.lifecycle_stage in ['won', 'lost']:
            continue
        
        score, action, why, signals, confidence = compute_lead_priority_score(c, site_visits, deals, tasks)
        
        # Determine estimated potential
        budget_str = f"₹{c.budget_max:,.0f}" if c.budget_max else (f"₹{c.budget_min:,.0f}" if c.budget_min else "₹75L - ₹1.5 Cr")
        if c.budget_max and c.budget_max >= 10000000:
            budget_str = f"₹{float(c.budget_max)/10000000:.2f} Cr"
        elif c.budget_max and c.budget_max >= 100000:
            budget_str = f"₹{float(c.budget_max)/100000:.1f} Lakh"

        action_items.append({
            'contact': c,
            'contact_id': c.id,
            'contact_name': c.full_name,
            'phone': c.phone,
            'whatsapp': c.whatsapp_number or c.phone,
            'email': c.email,
            'score': score,
            'lead_health': c.lead_health or 75,
            'recommended_action': action,
            'why': why,
            'signals': signals,
            'confidence': confidence,
            'potential_value': budget_str,
            'stage': c.lifecycle_stage,
            'stage_title': c.stage_title,
            'salesperson_name': c.owner_agent.full_name if c.owner_agent else "Unassigned"
        })

    # Sort descending by priority score
    action_items.sort(key=lambda x: x['score'], reverse=True)
    return action_items[:limit]
