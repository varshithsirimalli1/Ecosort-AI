"""Transparent EcoScore calculation and dashboard analytics service."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.action import WasteAction
from app.models.analysis import WasteAnalysis
from app.models.user import User

ACTION_POINTS: Dict[str, int] = {
    "prevention": 15,
    "reuse": 12,
    "composting": 10,
    "recycling": 8,
    "disposal": 5,
}

ECOSCORE_TIERS = [
    (300, "Earth Steward", "Sustained leadership in food-waste prevention and responsible sorting."),
    (150, "Canopy Guardian", "Consistent confirmed actions across prevention, composting, and recycling."),
    (80, "Sapling", "Strong momentum turning AI guidance into verified sustainable choices."),
    (30, "Sprout", "Building regular habits around food-waste reduction."),
    (0, "Seedling", "Starting your sustainable food-waste tracking journey."),
]


def get_tier_info(score: int) -> Dict[str, Any]:
    """Return current EcoScore tier and progress toward the next tier."""
    current_label = "Seedling"
    current_desc = ECOSCORE_TIERS[-1][2]
    next_threshold: int | None = 30
    prev_threshold = 0

    for idx, (threshold, label, desc) in enumerate(ECOSCORE_TIERS):
        if score >= threshold:
            current_label = label
            current_desc = desc
            prev_threshold = threshold
            next_threshold = ECOSCORE_TIERS[idx - 1][0] if idx > 0 else None
            break

    if next_threshold is None:
        progress_pct = 100
        points_to_next = 0
    else:
        span = max(1, next_threshold - prev_threshold)
        progress_pct = min(100, int(((score - prev_threshold) / span) * 100))
        points_to_next = max(0, next_threshold - score)

    return {
        "level": current_label,
        "description": current_desc,
        "next_level_threshold": next_threshold,
        "points_to_next_level": points_to_next,
        "progress_percent": progress_pct,
    }


def compute_dashboard_stats(db: Session, user: User) -> Dict[str, Any]:
    """Compute real database-backed EcoScore, action counts, and analysis metrics."""
    analyses = (
        db.execute(
            select(WasteAnalysis)
            .where(WasteAnalysis.user_id == user.id)
            .order_by(WasteAnalysis.created_at.desc())
        )
        .scalars()
        .all()
    )

    actions = (
        db.execute(
            select(WasteAction)
            .where(WasteAction.user_id == user.id)
            .order_by(WasteAction.created_at.desc())
        )
        .scalars()
        .all()
    )

    category_breakdown: Dict[str, int] = defaultdict(int)
    prevention_suggestions_reviewed = 0
    for item in analyses:
        category_breakdown[item.waste_category] += 1
        ai_data = item.ai_result or {}
        if isinstance(ai_data.get("waste_prevention"), list) and len(ai_data["waste_prevention"]) > 0:
            prevention_suggestions_reviewed += 1

    confirmed_actions = [a for a in actions if a.status == "completed"]
    confirmed_by_type: Dict[str, int] = {
        "prevention": 0,
        "reuse": 0,
        "composting": 0,
        "recycling": 0,
        "disposal": 0,
    }

    ecoscore = 0
    daily_points: Dict[str, Dict[str, Any]] = {}

    for act in confirmed_actions:
        pts = ACTION_POINTS.get(act.action_type, 5)
        ecoscore += pts
        if act.action_type in confirmed_by_type:
            confirmed_by_type[act.action_type] += 1

        event_dt = act.completed_at or act.created_at
        if event_dt.tzinfo is None:
            event_dt = event_dt.replace(tzinfo=timezone.utc)
        day_key = event_dt.date().isoformat()
        if day_key not in daily_points:
            daily_points[day_key] = {"date": day_key, "points": 0, "actions": 0}
        daily_points[day_key]["points"] += pts
        daily_points[day_key]["actions"] += 1

    progress_timeline = sorted(daily_points.values(), key=lambda row: row["date"])[-14:]

    achievements: List[Dict[str, Any]] = [
        {
            "id": "first_action",
            "title": "First Confirmed Action",
            "description": "Confirm at least 1 environmental action from an analysis or tracker.",
            "unlocked": len(confirmed_actions) >= 1,
        },
        {
            "id": "waste_preventer",
            "title": "Waste Preventer",
            "description": "Confirm 3 or more food-waste prevention actions.",
            "unlocked": confirmed_by_type["prevention"] >= 3,
        },
        {
            "id": "compost_builder",
            "title": "Compost Builder",
            "description": "Confirm 3 or more composting actions.",
            "unlocked": confirmed_by_type["composting"] >= 3,
        },
        {
            "id": "packaging_sorter",
            "title": "Packaging Sorter",
            "description": "Confirm 3 or more recycling actions.",
            "unlocked": confirmed_by_type["recycling"] >= 3,
        },
        {
            "id": "mindful_tracker",
            "title": "Mindful Tracker",
            "description": "Complete 5 or more AI waste analyses.",
            "unlocked": len(analyses) >= 5,
        },
        {
            "id": "eco_century",
            "title": "Eco Century",
            "description": "Reach an EcoScore of 100 or higher through confirmed actions.",
            "unlocked": ecoscore >= 100,
        },
    ]

    tier_info = get_tier_info(ecoscore)

    recent_activities = [
        {
            "id": str(act.id),
            "action_type": act.action_type,
            "action_description": act.action_description,
            "status": act.status,
            "points": ACTION_POINTS.get(act.action_type, 5) if act.status == "completed" else 0,
            "completed_at": (act.completed_at or act.created_at).isoformat(),
        }
        for act in actions[:8]
    ]

    return {
        "total_analyses": len(analyses),
        "categories_analyzed_count": len(category_breakdown),
        "category_breakdown": dict(category_breakdown),
        "prevention_suggestions_reviewed": prevention_suggestions_reviewed,
        "confirmed_actions_total": len(confirmed_actions),
        "confirmed_actions_by_type": confirmed_by_type,
        "composting_actions_confirmed": confirmed_by_type["composting"],
        "recycling_actions_confirmed": confirmed_by_type["recycling"],
        "prevention_actions_confirmed": confirmed_by_type["prevention"],
        "reuse_actions_confirmed": confirmed_by_type["reuse"],
        "disposal_actions_confirmed": confirmed_by_type["disposal"],
        "ecoscore": ecoscore,
        "tier": tier_info,
        "scoring_formula": {
            "rule": "Points are awarded only when you explicitly confirm completing an action — never merely for generating an AI analysis.",
            "weights": ACTION_POINTS,
        },
        "progress_timeline": progress_timeline,
        "achievements": achievements,
        "recent_activities": recent_activities,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }
