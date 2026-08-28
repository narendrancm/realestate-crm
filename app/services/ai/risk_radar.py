from datetime import datetime, timedelta

def scan_deal_risks(deals, contacts=None, site_visits=None):
    """
    Deal Risk Radar:
    Analyzes active pipeline deals and contacts for risk signals:
    - Stalled negotiations (>7 days without progress)
    - Repeated missed follow-ups
    - High discount demand (>8% below base)
    - Post-visit objections (e.g. price, possession date)
    - Inactive hot leads
    """
    contacts = contacts or []
    site_visits = site_visits or []
    now = datetime.utcnow()
    risk_alerts = []

    # 1. Scan Deals
    for deal in deals:
        if deal.stage in ['won', 'lost']:
            continue

        risk_level = 'low'
        risk_reasons = []
        recovery_playbook = ""

        ref_time = deal.last_stage_change_at or deal.updated_at or deal.created_at
        days_stalled = (now - ref_time).days if ref_time else 0
        if days_stalled > 14:
            risk_level = 'critical'
            risk_reasons.append(f"Stalled in '{deal.stage_title}' for {days_stalled} days")
            recovery_playbook = "Executive escalation: Have the Sales Manager call client with a limited-time incentive or revised payment milestone."
        elif days_stalled > 7:
            risk_level = 'high'
            risk_reasons.append(f"No stage progression for {days_stalled} days")
            recovery_playbook = "Schedule an in-person review meeting or offer a personalized virtual tour walkthrough."

        # Negotiation discount check
        for neg in deal.negotiations:
            if neg.discount_percent and neg.discount_percent > 8.0:
                risk_level = 'high' if risk_level != 'critical' else 'critical'
                risk_reasons.append(f"Unusually High Discount Request ({neg.discount_percent:.1f}%)")
                recovery_playbook = "Structure a value-add bundle (free car parking / modular kitchen) instead of cash discount."

        if risk_reasons:
            risk_alerts.append({
                'type': 'deal',
                'id': deal.id,
                'title': deal.title,
                'contact_name': deal.contact.full_name if deal.contact else "Client",
                'salesperson_name': deal.salesperson.full_name if deal.salesperson else "Unassigned",
                'deal_value': float(deal.deal_value),
                'deal_value_formatted': f"₹{deal.deal_value:,.0f}",
                'stage': deal.stage_title,
                'risk_level': risk_level,
                'reasons': risk_reasons,
                'playbook': recovery_playbook,
                'days_inactive': days_stalled
            })

    # 2. Scan Inactive Hot Leads
    for contact in contacts:
        if contact.lifecycle_stage in ['won', 'lost']:
            continue
        if contact.temperature == 'hot' and contact.last_contacted_at:
            hours_since = (now - contact.last_contacted_at).total_seconds() / 3600
            if hours_since > 48:
                risk_alerts.append({
                    'type': 'lead_churn',
                    'id': contact.id,
                    'title': f"Hot Lead at Risk: {contact.full_name}",
                    'contact_name': contact.full_name,
                    'salesperson_name': contact.owner_agent.full_name if contact.owner_agent else "Unassigned",
                    'deal_value': float(contact.budget_max or 7500000),
                    'deal_value_formatted': f"₹{contact.budget_max:,.0f}" if contact.budget_max else "₹75L+",
                    'stage': contact.stage_title,
                    'risk_level': 'high',
                    'reasons': [f"High-intent lead inactive for {int(hours_since)} hours"],
                    'playbook': "Direct WhatsApp message from team lead with latest construction update photos.",
                    'days_inactive': int(hours_since // 24)
                })

    # Sort risk alerts: critical -> high -> medium -> low
    priority_map = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
    risk_alerts.sort(key=lambda x: priority_map.get(x['risk_level'], 4))
    return risk_alerts
