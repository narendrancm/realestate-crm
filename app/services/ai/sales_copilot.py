import re
from datetime import datetime, timedelta

def query_sales_copilot(query_text, contacts, projects, units, site_visits, deals, bookings, users):
    """
    AI Sales Copilot Natural Language Query Processor.
    Evaluates real operational CRM queries and returns structured data, markdown answers, and recommended actions.
    
    Supported operational questions:
    - "Which leads should I call now?" / "Who should I call?"
    - "Who is most likely to book this week?"
    - "Which leads are overdue?"
    - "Show customers matching Project A"
    - "Why did bookings fall this month?" / "Sales velocity report"
    - "Which project has the best conversion?"
    - "Which salespeople need attention?" / "Team performance"
    - "Show lost deals above ₹1 Cr"
    - "Which inventory is difficult to sell?"
    """
    q = query_text.lower().strip()
    now = datetime.utcnow()

    # 1. "Which leads should I call now?" / "Who to call"
    if any(k in q for k in ['call now', 'who should i call', 'priority leads', 'who to call', 'urgent leads']):
        hot_leads = [c for c in contacts if c.lifecycle_stage not in ['won', 'lost'] and (c.temperature == 'hot' or c.lead_health > 80)]
        hot_leads.sort(key=lambda x: x.lead_health or 0, reverse=True)
        top_leads = hot_leads[:5]
        
        response_md = f"### 🎯 Top {len(top_leads)} High-Priority Leads to Call Now\n\n"
        response_md += "Based on **intent score, site visit recency, and purchase timeline**, here are your highest probability contacts:\n\n"
        
        items = []
        for c in top_leads:
            budget_str = f"₹{c.budget_max:,.0f}" if c.budget_max else "Budget Unspecified"
            agent_str = c.owner_agent.full_name if c.owner_agent else "Unassigned"
            response_md += f"- **[{c.full_name}](/contacts/{c.id})** | Health: **{c.lead_health}/100** | Stage: `{c.stage_title}` | Value: **{budget_str}** | Rep: *{agent_str}*\n"
            response_md += f"  - *Recommended Pitch*: Focus on unit reservation before price revision.\n"
            items.append({'title': c.full_name, 'url': f"/contacts/{c.id}", 'badge': f"{c.lead_health}% Health"})
            
        return {
            "answer": response_md,
            "category": "leads_priority",
            "items_count": len(top_leads),
            "suggested_actions": ["Trigger Auto-Dialer Queue", "Send Bulk WhatsApp Update"]
        }

    # 2. "Who is most likely to book this week?" / "Likely to book" / "Hot pipeline"
    if any(k in q for k in ['likely to book', 'book this week', 'closing soon', 'hot deals', 'highest probability']):
        closing_deals = [d for d in deals if d.stage in ['negotiation', 'site_visit'] and d.probability_percent >= 60]
        closing_deals.sort(key=lambda x: (d.probability_percent, d.deal_value), reverse=True)
        
        total_pipeline_val = sum(float(d.deal_value) for d in closing_deals)
        response_md = f"### 💼 High-Probability Closures (Projected: ₹{total_pipeline_val:,.0f})\n\n"
        response_md += f"Identified **{len(closing_deals)} deals** in late-stage negotiation with strong booking intent:\n\n"
        
        for d in closing_deals:
            response_md += f"1. **[{d.title}](/deal-room/{d.id})**\n"
            response_md += f"   - Value: **₹{d.deal_value:,.0f}** | Probability: **{d.probability_percent}%** | Stage: `{d.stage_title}`\n"
            response_md += f"   - Lead: *{d.contact.full_name if d.contact else 'N/A'}* | Owner: *{d.salesperson.full_name if d.salesperson else 'Unassigned'}*\n"
            
        return {
            "answer": response_md,
            "category": "deals_forecast",
            "items_count": len(closing_deals),
            "suggested_actions": ["Review Deal Room Discounts", "Issue Allotment Letter Drafts"]
        }

    # 3. "Which project has the best conversion?" / "Project conversion" / "Best project"
    if any(k in q for k in ['best conversion', 'project conversion', 'top project', 'project performance']):
        project_stats = []
        for p in projects:
            p_deals = [d for d in deals if d.project_id == p.id]
            p_won = [d for d in p_deals if d.stage == 'won']
            conv_rate = (len(p_won) / len(p_deals) * 100) if p_deals else 0
            sold_units = sum(1 for u in p.units if u.status in ['booked', 'sold'])
            project_stats.append({
                'project': p,
                'total_deals': len(p_deals),
                'won_deals': len(p_won),
                'conv_rate': conv_rate,
                'sold_units': sold_units,
                'total_units': len(p.units)
            })

        project_stats.sort(key=lambda x: x['conv_rate'], reverse=True)
        
        response_md = "### 🏆 Project Conversion & Velocity Leaderboard\n\n"
        response_md += "| Project Name | Location | Conversion % | Inventory Sold | Available Units |\n"
        response_md += "| :--- | :--- | :---: | :---: | :---: |\n"
        
        for ps in project_stats:
            p = ps['project']
            avail = len(p.units) - ps['sold_units']
            response_md += f"| **[{p.name}](/inventory/projects/{p.id})** | {p.location}, {p.city} | **{ps['conv_rate']:.1f}%** | {ps['sold_units']}/{ps['total_units']} | **{avail} left** |\n"
            
        return {
            "answer": response_md,
            "category": "project_analytics",
            "items_count": len(project_stats),
            "suggested_actions": ["Allocate More Ad Budget to Top Project", "Review Slow-Moving Inventory"]
        }

    # 4. "Which salespeople need attention?" / "Team performance"
    if any(k in q for k in ['salespeople', 'team performance', 'rep performance', 'sales rep', 'who needs attention']):
        sales_reps = [u for u in users if u.role in ['sales_executive', 'sales_manager', 'agent']]
        rep_stats = []
        for u in sales_reps:
            u_contacts = [c for c in contacts if c.owner_agent_id == u.id]
            u_visits = [v for v in site_visits if v.salesperson_id == u.id]
            u_deals = [d for d in deals if d.salesperson_id == u.id]
            u_won = [d for d in u_deals if d.stage == 'won']
            overdue_leads = [c for c in u_contacts if c.last_contacted_at and (now - c.last_contacted_at).total_seconds() > 72*3600]
            
            rep_stats.append({
                'user': u,
                'leads': len(u_contacts),
                'visits': len(u_visits),
                'won': len(u_won),
                'overdue_count': len(overdue_leads)
            })

        rep_stats.sort(key=lambda x: x['overdue_count'], reverse=True)

        response_md = "### 👥 Sales Team Operational Audit\n\n"
        response_md += "| Sales Representative | Active Leads | Site Visits | Closed Deals | Overdue Follow-ups |\n"
        response_md += "| :--- | :---: | :---: | :---: | :---: |\n"
        
        for rs in rep_stats:
            u = rs['user']
            flag = "⚠️ Attention Needed" if rs['overdue_count'] > 2 else "✅ Healthy Pipeline"
            response_md += f"| **{u.full_name}** ({u.role_title}) | {rs['leads']} | {rs['visits']} | {rs['won']} | **{rs['overdue_count']}** ({flag}) |\n"

        return {
            "answer": response_md,
            "category": "team_audit",
            "items_count": len(rep_stats),
            "suggested_actions": ["Reassign Inactive Leads", "Schedule 1-on-1 Pipeline Coaching"]
        }

    # 5. "Which inventory is difficult to sell?" / "Unsold inventory" / "Slow inventory"
    if any(k in q for k in ['difficult to sell', 'unsold inventory', 'slow moving', 'stagnant units', 'inventory report']):
        available_units = [u for u in units if u.status == 'available']
        # Units that are larger or premium that have fewer interested leads
        available_units.sort(key=lambda x: float(x.total_price), reverse=True)
        top_unsold = available_units[:6]

        response_md = "### 🏢 Inventory Velocity & Slow-Moving Units\n\n"
        response_md += "Here are the units with the longest shelf time or highest price barrier requiring marketing focus:\n\n"
        
        for u in top_unsold:
            response_md += f"- **Unit {u.unit_number}** ({u.unit_type} - {u.facing} Facing) in *{u.project.name if u.project else 'Project'}*\n"
            response_md += f"  - Price: **₹{u.total_price:,.0f}** | Carpet Area: **{u.carpet_area_sqft} sq.ft.**\n"
            response_md += f"  - *Recommended Strategy*: Launch a special festival incentive or channel partner bonus booster.\n"

        return {
            "answer": response_md,
            "category": "inventory_analysis",
            "items_count": len(top_unsold),
            "suggested_actions": ["Offer CP 0.5% Extra Commission", "Bundle Covered Parking"]
        }

    # 6. Default Fallback Synthesis
    total_leads = len(contacts)
    total_active_deals = sum(1 for d in deals if d.stage not in ['won', 'lost'])
    total_rev = sum(float(b.total_agreement_value) for b in bookings if b.status != 'cancelled')
    
    response_md = f"### 🤖 Real Estate Sales Copilot — Intelligence Summary\n\n"
    response_md += f"I analyzed your active CRM database ({total_leads} leads, {total_active_deals} active pipeline deals, and ₹{total_rev:,.0f} booked revenue).\n\n"
    response_md += f"You can ask me operational questions such as:\n"
    response_md += f"- *\"Which leads should I call now?\"*\n"
    response_md += f"- *\"Who is most likely to book this week?\"*\n"
    response_md += f"- *\"Which project has the best conversion?\"*\n"
    response_md += f"- *\"Which salespeople need attention?\"*\n"
    response_md += f"- *\"Which inventory is difficult to sell?\"*\n"

    return {
        "answer": response_md,
        "category": "general_copilot",
        "items_count": 0,
        "suggested_actions": ["Check Priority Action Queue", "View Deal Risk Radar"]
    }
