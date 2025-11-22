"""
Scoring Module
==============

Custom scoring algorithm that combines static analysis results and AI feedback
to generate a comprehensive code quality score (0-100).

Scoring Breakdown:
- Static Analysis: 50 points
  - Pylint: 15 points
  - Flake8: 10 points
  - Bandit: 10 points
  - Radon Complexity: 10 points
  - Radon Maintainability: 5 points
- AI Review Quality: 30 points
  - Issue severity assessment
  - Code structure analysis
- RAG Enhancement: 20 points
  - Best practices applied
  - Context relevance
"""

import re
import logging
from typing import Dict, Tuple

logger = logging.getLogger(__name__)


def calculate_code_score(
    static_analysis: Dict[str, str],
    ai_review: str,
    rag_enabled: bool,
    best_practices_count: int
) -> Tuple[int, Dict[str, int]]:
    """
    Calculate comprehensive code quality score.
    
    Args:
        static_analysis: Dictionary with results from static analysis tools
        ai_review: AI-generated review text
        rag_enabled: Whether RAG was used
        best_practices_count: Number of best practices retrieved
        
    Returns:
        Tuple of (total_score, breakdown_dict)
    """
    breakdown = {}
    
    # 1. Pylint Score (15 points max)
    pylint_score = _score_pylint(static_analysis.get('pylint', ''))
    breakdown['pylint'] = pylint_score
    
    # 2. Flake8 Score (10 points max)
    flake8_score = _score_flake8(static_analysis.get('flake8', ''))
    breakdown['flake8'] = flake8_score
    
    # 3. Bandit Security Score (10 points max)
    bandit_score = _score_bandit(static_analysis.get('bandit', ''))
    breakdown['bandit'] = bandit_score
    
    # 4. Radon Complexity Score (10 points max)
    complexity_score = _score_complexity(static_analysis.get('complexity', ''))
    breakdown['complexity'] = complexity_score
    
    # 5. Radon Maintainability Score (5 points max)
    maintainability_score = _score_maintainability(static_analysis.get('maintainability', ''))
    breakdown['maintainability'] = maintainability_score
    
    # 6. AI Review Quality Score (30 points max)
    ai_score = _score_ai_review(ai_review)
    breakdown['ai_quality'] = ai_score
    
    # 7. RAG Enhancement Score (20 points max)
    rag_score = _score_rag(rag_enabled, best_practices_count, ai_review)
    breakdown['rag_enhancement'] = rag_score
    
    # Calculate total
    total_score = sum(breakdown.values())
    
    logger.info(f"Code quality score calculated: {total_score}/100")
    logger.info(f"Score breakdown: {breakdown}")
    
    return total_score, breakdown


def _score_pylint(pylint_output: str) -> int:
    """Score based on Pylint output (15 points max)."""
    if not pylint_output or 'Analysis failed' in pylint_output:
        return 7  # Neutral score if analysis failed
    
    # Extract Pylint rating (e.g., "rated at 8.50/10")
    rating_match = re.search(r'rated at ([\d.]+)/10', pylint_output)
    if rating_match:
        rating = float(rating_match.group(1))
        # Convert 0-10 scale to 0-15 scale
        score = int((rating / 10.0) * 15)
        return score
    
    # Count issues by severity
    critical_issues = len(re.findall(r'[EF]\d{4}:', pylint_output))  # Errors/Fatal
    warnings = len(re.findall(r'[WR]\d{4}:', pylint_output))  # Warnings/Refactor
    conventions = len(re.findall(r'C\d{4}:', pylint_output))  # Conventions
    
    # Deduct points
    score = 15
    score -= critical_issues * 3  # -3 per error
    score -= warnings * 1.5  # -1.5 per warning
    score -= conventions * 0.5  # -0.5 per convention
    
    return max(0, int(score))


def _score_flake8(flake8_output: str) -> int:
    """Score based on Flake8 output (10 points max)."""
    if not flake8_output or 'Analysis failed' in flake8_output:
        return 5
    
    # Check if no issues
    if 'No issues found' in flake8_output or len(flake8_output.strip()) < 10:
        return 10
    
    # Count issues
    lines = flake8_output.strip().split('\n')
    issue_count = len([line for line in lines if '.py:' in line])
    
    # Deduct points (-1 per issue, min 0)
    score = 10 - issue_count
    return max(0, score)


def _score_bandit(bandit_output: str) -> int:
    """Score based on Bandit security scan (10 points max)."""
    if not bandit_output or 'Analysis failed' in bandit_output:
        return 5
    
    # Check for "No issues identified"
    if 'No issues identified' in bandit_output:
        return 10
    
    # Parse severity counts
    high = len(re.findall(r'High: \d+', bandit_output))
    medium = len(re.findall(r'Medium: \d+', bandit_output))
    low = len(re.findall(r'Low: \d+', bandit_output))
    
    # Extract numbers
    high_count = int(re.search(r'High: (\d+)', bandit_output).group(1)) if high else 0
    medium_count = int(re.search(r'Medium: (\d+)', bandit_output).group(1)) if medium else 0
    low_count = int(re.search(r'Low: (\d+)', bandit_output).group(1)) if low else 0
    
    # Deduct points
    score = 10
    score -= high_count * 5  # -5 per high severity
    score -= medium_count * 2  # -2 per medium
    score -= low_count * 1  # -1 per low
    
    return max(0, score)


def _score_complexity(complexity_output: str) -> int:
    """Score based on cyclomatic complexity (10 points max)."""
    if not complexity_output or 'Analysis failed' in complexity_output:
        return 5
    
    # Check for "No issues found"
    if 'No issues found' in complexity_output or 'radon cc: No issues found' in complexity_output:
        return 10
    
    # Parse average complexity
    avg_match = re.search(r'Average complexity: ([A-F]) \(([\d.]+)\)', complexity_output)
    if avg_match:
        grade = avg_match.group(1)
        # A=10, B=8, C=6, D=4, E=2, F=0
        grade_scores = {'A': 10, 'B': 8, 'C': 6, 'D': 4, 'E': 2, 'F': 0}
        return grade_scores.get(grade, 5)
    
    # Count high complexity functions (D, E, F grades)
    high_complexity = len(re.findall(r' - [DEF] \(', complexity_output))
    score = 10 - (high_complexity * 2)
    
    return max(0, score)


def _score_maintainability(maintainability_output: str) -> int:
    """Score based on maintainability index (5 points max)."""
    if not maintainability_output or 'Analysis failed' in maintainability_output:
        return 2
    
    # Parse maintainability grade (e.g., "- A (100.00)")
    grade_match = re.search(r' - ([A-F]) \(([\d.]+)\)', maintainability_output)
    if grade_match:
        grade = grade_match.group(1)
        # A=5, B=4, C=3, D=2, E=1, F=0
        grade_scores = {'A': 5, 'B': 4, 'C': 3, 'D': 2, 'E': 1, 'F': 0}
        return grade_scores.get(grade, 2)
    
    return 2


def _score_ai_review(ai_review: str) -> int:
    """Score based on AI review analysis (30 points max)."""
    if not ai_review or len(ai_review) < 50:
        return 10
    
    score = 30
    
    # Check for issue severity mentions
    if 'Critical' in ai_review or 'critical' in ai_review.lower():
        score -= 10
    
    if 'High Priority' in ai_review or 'high priority' in ai_review.lower():
        score -= 5
    
    if 'Medium Priority' in ai_review or 'medium priority' in ai_review.lower():
        score -= 2
    
    # Look for positive indicators
    if 'No issues' in ai_review or 'excellent' in ai_review.lower():
        score = 30
    
    if 'well-written' in ai_review.lower() or 'good practices' in ai_review.lower():
        score = min(30, score + 5)
    
    return max(0, score)


def _score_rag(rag_enabled: bool, best_practices_count: int, ai_review: str) -> int:
    """Score based on RAG enhancement (20 points max)."""
    if not rag_enabled:
        return 0  # No RAG used
    
    score = 0
    
    # Base score for RAG being enabled
    score += 5
    
    # Score based on number of best practices retrieved
    if best_practices_count >= 5:
        score += 5
    elif best_practices_count >= 3:
        score += 3
    elif best_practices_count >= 1:
        score += 1
    
    # Check if AI review references the retrieved rules
    rule_references = len(re.findall(r'RULE \d+', ai_review))
    if rule_references >= 3:
        score += 10
    elif rule_references >= 1:
        score += 5
    
    return min(20, score)


def get_score_grade(score: int) -> str:
    """Convert numeric score to letter grade."""
    if score >= 90:
        return 'A'
    elif score >= 80:
        return 'B'
    elif score >= 70:
        return 'C'
    elif score >= 60:
        return 'D'
    else:
        return 'F'


def get_score_message(score: int) -> str:
    """Get encouraging message based on score."""
    if score >= 90:
        return "Excellent! Your code meets high quality standards."
    elif score >= 80:
        return "Good job! Minor improvements can make it great."
    elif score >= 70:
        return "Decent code. Address the highlighted issues."
    elif score >= 60:
        return "Needs improvement. Focus on the critical issues."
    else:
        return "Significant issues found. Major refactoring recommended."
