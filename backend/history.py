"""
Historical Tracking Module
==========================

Tracks code review history to show improvement over time.
Stores review results in JSON file for persistence.

Features:
- Store review history with timestamps
- Calculate improvement trends
- Show statistics (average score, best/worst)
- Track specific metric improvements
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# History file location
HISTORY_FILE = Path(__file__).parent / "review_history.json"


def save_review_to_history(
    code_hash: str,
    score: int,
    breakdown: Dict[str, int],
    static_analysis: Dict[str, str],
    ai_review_length: int,
    rag_enabled: bool
) -> Dict:
    """
    Save a code review to history.
    
    Args:
        code_hash: Hash of the code for tracking
        score: Total quality score
        breakdown: Score breakdown by component
        static_analysis: Static analysis results
        ai_review_length: Length of AI review
        rag_enabled: Whether RAG was used
        
    Returns:
        Dict with history stats and saved entry
    """
    # Load existing history
    history = _load_history()
    
    # Create new entry
    entry = {
        "timestamp": datetime.now().isoformat(),
        "code_hash": code_hash,
        "score": score,
        "breakdown": breakdown,
        "metadata": {
            "ai_review_length": ai_review_length,
            "rag_enabled": rag_enabled,
            "tools_count": len(static_analysis)
        }
    }
    
    # Add to history
    history.append(entry)
    
    # Keep only last 100 reviews
    if len(history) > 100:
        history = history[-100:]
    
    # Save back to file
    _save_history(history)
    
    logger.info(f"Saved review to history. Total reviews: {len(history)}")
    
    # Calculate statistics
    stats = calculate_statistics(history)
    
    return {
        "entry": entry,
        "total_reviews": len(history),
        "stats": stats
    }


def get_review_history(limit: int = 10) -> List[Dict]:
    """
    Get recent review history.
    
    Args:
        limit: Maximum number of recent reviews to return
        
    Returns:
        List of recent review entries
    """
    history = _load_history()
    return history[-limit:]


def calculate_statistics(history: Optional[List[Dict]] = None) -> Dict:
    """
    Calculate statistics from review history.
    
    Args:
        history: Optional history list, will load if not provided
        
    Returns:
        Dict with various statistics
    """
    if history is None:
        history = _load_history()
    
    if not history:
        return {
            "total_reviews": 0,
            "average_score": 0,
            "best_score": 0,
            "worst_score": 0,
            "improvement_trend": 0,
            "recent_average": 0
        }
    
    scores = [entry["score"] for entry in history]
    
    # Basic stats
    stats = {
        "total_reviews": len(history),
        "average_score": round(sum(scores) / len(scores), 1),
        "best_score": max(scores),
        "worst_score": min(scores),
    }
    
    # Calculate improvement trend (last 5 vs previous 5)
    if len(scores) >= 10:
        recent_5 = sum(scores[-5:]) / 5
        previous_5 = sum(scores[-10:-5]) / 5
        stats["improvement_trend"] = round(recent_5 - previous_5, 1)
    else:
        stats["improvement_trend"] = 0
    
    # Recent average (last 5 reviews)
    recent_count = min(5, len(scores))
    stats["recent_average"] = round(sum(scores[-recent_count:]) / recent_count, 1)
    
    # Most improved area
    if len(history) >= 2:
        latest = history[-1]["breakdown"]
        previous = history[-2]["breakdown"]
        
        improvements = {}
        for key in latest:
            if key in previous:
                diff = latest[key] - previous[key]
                improvements[key] = diff
        
        if improvements:
            most_improved = max(improvements.items(), key=lambda x: x[1])
            stats["most_improved_area"] = most_improved[0]
            stats["improvement_amount"] = most_improved[1]
    
    # Score distribution
    stats["score_distribution"] = {
        "A (90-100)": len([s for s in scores if s >= 90]),
        "B (80-89)": len([s for s in scores if 80 <= s < 90]),
        "C (70-79)": len([s for s in scores if 70 <= s < 80]),
        "D (60-69)": len([s for s in scores if 60 <= s < 70]),
        "F (0-59)": len([s for s in scores if s < 60]),
    }
    
    return stats


def get_improvement_insights(history: Optional[List[Dict]] = None) -> List[str]:
    """
    Generate improvement insights based on history.
    
    Args:
        history: Optional history list
        
    Returns:
        List of insight strings
    """
    if history is None:
        history = _load_history()
    
    if len(history) < 2:
        return ["Submit more code for review to track improvement trends!"]
    
    insights = []
    stats = calculate_statistics(history)
    
    # Overall trend
    if stats["improvement_trend"] > 5:
        insights.append(f"Great progress! Your recent reviews improved by {stats['improvement_trend']} points!")
    elif stats["improvement_trend"] < -5:
        insights.append(f"Recent scores declined by {abs(stats['improvement_trend'])} points. Review the feedback carefully.")
    else:
        insights.append(f"Your scores are stable around {stats['recent_average']}.")
    
    # Best/worst comparison
    score_range = stats["best_score"] - stats["worst_score"]
    if score_range > 30:
        insights.append(f"Focus on consistency. Your scores vary by {score_range} points.")
    
    # Specific area improvement
    if "most_improved_area" in stats and stats["improvement_amount"] > 0:
        area = stats["most_improved_area"].replace('_', ' ').title()
        insights.append(f"Biggest improvement: {area} (+{stats['improvement_amount']} points)")
    
    # Achievements
    if stats["best_score"] >= 90:
        insights.append("Achievement unlocked: Reached 90+ score!")
    
    if stats["average_score"] >= 80:
        insights.append(f"Your average score is {stats['average_score']} - keep up the good work!")
    
    # Grade distribution insight
    dist = stats["score_distribution"]
    a_count = dist["A (90-100)"]
    if a_count > 0:
        insights.append(f"You've achieved A-grade {a_count} time(s)!")
    
    return insights


def _load_history() -> List[Dict]:
    """Load history from JSON file."""
    if not HISTORY_FILE.exists():
        return []
    
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load history: {e}")
        return []


def _save_history(history: List[Dict]) -> None:
    """Save history to JSON file."""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=2)
        logger.info(f"History saved successfully to {HISTORY_FILE}")
    except Exception as e:
        logger.error(f"Failed to save history: {e}")


def clear_history() -> bool:
    """Clear all history (use with caution)."""
    try:
        if HISTORY_FILE.exists():
            HISTORY_FILE.unlink()
        logger.info("History cleared successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to clear history: {e}")
        return False


def get_code_hash(code: str) -> str:
    """Generate a hash for code content."""
    import hashlib
    return hashlib.md5(code.encode()).hexdigest()[:12]
