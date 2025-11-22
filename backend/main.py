# main.py
# FastAPI application entry point - Level-3 with RAG Integration
# This file contains the main FastAPI app instance and route definitions

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, List
import logging
import ast

from reviewer import review_code
from static_analyzer import run_static_analysis
from rag_retriever import retrieve_best_practices
from scoring import calculate_code_score, get_score_grade, get_score_message
from history import save_review_to_history, get_review_history, calculate_statistics, get_improvement_insights, get_code_hash

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AI Code Reviewer API - Level-3 with RAG",
    description="API for reviewing Python code using AI with Retrieval-Augmented Generation",
    version="3.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_language_name(indicator: str) -> str:
    """Get human-readable language name from indicator"""
    language_map = {
        '#include': 'C/C++',
        'public class': 'Java',
        'private class': 'Java',
        'public static void main': 'Java',
        'console.log': 'JavaScript',
        'System.out.': 'Java',
        'std::': 'C++',
        'namespace ': 'C++/C#',
        'package ': 'Java',
        'function(': 'JavaScript',
        '=>': 'JavaScript',
        'const ': 'JavaScript',
        'let ': 'JavaScript',
        'var ': 'JavaScript',
        '<?php': 'PHP',
        '<%': 'JSP/ASP',
        'BEGIN': 'Perl/Ruby',
        'int main(': 'C/C++',
        'void main(': 'C/C++',
        '#define': 'C/C++',
        'typedef': 'C/C++',
        'malloc(': 'C',
        'free(': 'C',
        'System.Console': 'C#',
        'using System': 'C#',
        'using namespace': 'C++'
    }
    return language_map.get(indicator, 'another language')


def is_valid_python_code(code: str) -> tuple[bool, str]:
    """
    Check if the provided string is valid Python code.
    Returns: (is_valid, error_message)
    """
    code = code.strip()
    
    logger.info(f"Validating code input: {code[:50]}...")
    
    # Check minimum length
    if len(code) < 3:
        logger.info("Validation failed: Code too short")
        return False, "Code is too short. Please provide meaningful Python code to review."
    
    # Remove comments and strings to avoid false positives
    code_without_strings_comments = code
    try:
        # Try to parse and extract only code (not strings/comments)
        import re
        # Remove single-line comments
        code_without_strings_comments = re.sub(r'#.*$', '', code, flags=re.MULTILINE)
        # Remove triple-quoted strings
        code_without_strings_comments = re.sub(r'"""[\s\S]*?"""', '', code_without_strings_comments)
        code_without_strings_comments = re.sub(r"'''[\s\S]*?'''", '', code_without_strings_comments)
        # Remove single/double quoted strings
        code_without_strings_comments = re.sub(r'"[^"]*"', '', code_without_strings_comments)
        code_without_strings_comments = re.sub(r"'[^']*'", '', code_without_strings_comments)
    except:
        pass  # If regex fails, use original code
    
    # Check for non-Python language indicators (reject other languages)
    # Only check in code without strings/comments to avoid false positives
    non_python_indicators = [
        '#include', 'public class', 'private class', 'public static void main',
        'console.log', 'System.out.', 'std::', 'namespace ', 'package ',
        'function(', '=>', 'const ', 'let ', 'var ', '<?php', '<%', 'BEGIN',
        'int main(', 'void main(', '#define', 'typedef', 'malloc(', 'free(',
        'System.Console', 'using System', 'using namespace'
    ]
    
    for indicator in non_python_indicators:
        if indicator in code_without_strings_comments:
            logger.info(f"Validation failed: Non-Python language detected ({indicator})")
            return False, f"This appears to be {get_language_name(indicator)} code, not Python. This tool only reviews Python code."
    
    # Check if it's just plain text (no Python keywords or syntax)
    python_indicators = [
        'def ', 'class ', 'import ', 'from ', 'if ', 'for ', 'while ', 
        'try:', 'except:', 'with ', 'return', 'print(', '=', ':', 
        'lambda', 'async ', 'await ', '@', 'raise', 'assert'
    ]
    
    has_python_syntax = any(indicator in code for indicator in python_indicators)
    logger.info(f"Has Python syntax indicators: {has_python_syntax}")
    
    # Reject plain text or simple strings
    if not has_python_syntax and len(code.split()) <= 5:
        logger.info("Validation failed: Plain text detected")
        return False, "This looks like plain text, not Python code. Please provide actual Python code to review (functions, classes, loops, etc.)."
    
    # Try to parse as Python
    try:
        tree = ast.parse(code)
        logger.info(f"Code parsed successfully. AST body length: {len(tree.body)}")
        
        # Check if it's just a simple expression (like a string literal or number)
        if len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr):
            expr = tree.body[0].value
            logger.info(f"Single expression detected. Type: {type(expr).__name__}")
            
            # Reject if it's just a constant (string, number, etc.)
            if isinstance(expr, (ast.Constant, ast.Str, ast.Num)):
                logger.info("Validation failed: Just a string/number literal")
                return False, "This is just a string/number literal, not executable Python code. Please provide actual code (functions, classes, statements, etc.)."
            
            # Also check for Name nodes (single variable names like "hello")
            if isinstance(expr, ast.Name):
                logger.info("Validation failed: Just a variable name")
                return False, "This is just a variable name, not executable code. Please provide actual Python code (functions, classes, statements, etc.)."
        
        # If parsed successfully and has meaningful code, accept it
        logger.info("Validation passed")
        return True, ""
        
    except SyntaxError as e:
        logger.info(f"SyntaxError during parsing: {e}")
        # If it has Python syntax but has errors, that's okay - we'll review it
        if has_python_syntax:
            logger.info("Accepting code with syntax errors for review")
            return True, ""
        # If it doesn't have Python syntax and can't parse, reject it
        logger.info("Validation failed: Not valid Python")
        return False, f"This doesn't appear to be valid Python code. Please provide Python code for review."
    except Exception as e:
        logger.info(f"Exception during validation: {e}")
        # Other errors - if it looks like Python, accept it
        if has_python_syntax:
            return True, ""
        return False, "Unable to parse input. Please provide valid Python code."


# Request/Response Models
class CodeReviewRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=50000, description="Python code to review (max 50k characters)")
    
    @field_validator('code')
    @classmethod
    def validate_code(cls, v):
        if not v or v.strip() == "":
            raise ValueError("Code cannot be empty")
        
        # Check if it's valid Python code
        is_valid, error_msg = is_valid_python_code(v)
        if not is_valid:
            raise ValueError(error_msg)
        
        return v


class CodeReviewResponse(BaseModel):
    review: str = Field(..., description="AI-generated code review with RAG-enhanced feedback")
    analysis: Dict[str, str] = Field(..., description="Static analysis results from 5 professional tools")
    rules: List[str] = Field(default_factory=list, description="List of relevant best practice rules retrieved from knowledge base")
    status: str = Field(default="success", description="Status of the review")
    rag_enabled: bool = Field(default=True, description="Whether RAG (Retrieval-Augmented Generation) was used")
    best_practices_count: int = Field(default=0, description="Number of best practices retrieved from knowledge base")
    score: int = Field(default=0, description="Overall code quality score (0-100)")
    grade: str = Field(default="F", description="Letter grade (A-F)")
    score_breakdown: Dict[str, int] = Field(default_factory=dict, description="Detailed score breakdown by component")
    score_message: str = Field(default="", description="Encouraging message based on score")
    history_stats: Optional[Dict] = Field(default=None, description="Historical statistics and improvement insights")


class ErrorResponse(BaseModel):
    detail: str
    status: str = "error"


# Health check endpoint
@app.get("/")
async def root():
    """Root endpoint - API health check"""
    return {
        "message": "AI Code Reviewer API is running (Level-3 with RAG)",
        "version": "3.0.0",
        "features": [
            "5 Static Analysis Tools (Pylint, Flake8, Bandit, Radon)",
            "RAG (Retrieval-Augmented Generation) with 96-chunk Knowledge Base",
            "AI Review (OpenAI GPT / Google Gemini)",
            "Anti-Hallucination Prompts"
        ],
        "endpoints": {
            "review": "/review (POST)",
            "health": "/health (GET)"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint with RAG status"""
    try:
        # Test RAG availability
        test_practices = retrieve_best_practices("test", k=1)
        rag_status = "operational" if test_practices else "degraded"
    except Exception:
        rag_status = "unavailable"
    
    return {
        "status": "healthy",
        "service": "AI Code Reviewer - Level-3",
        "rag_status": rag_status,
        "features": {
            "static_analysis": "operational",
            "rag": rag_status,
            "ai_review": "operational"
        }
    }


# Main code review endpoint
@app.post(
    "/review",
    response_model=CodeReviewResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    }
)
async def review_code_endpoint(request: CodeReviewRequest):
    """
    Review Python code using AI with Level-3 RAG + Static Analysis
    
    This endpoint performs comprehensive code review by:
    1. Running static analysis (Pylint, Flake8, Bandit, Radon CC, Radon MI)
    2. Retrieving relevant best practices via RAG from knowledge base
    3. Integrating both contexts with AI review
    4. Returning structured analysis and RAG-enhanced AI insights
    
    RAG (Retrieval-Augmented Generation):
    - Retrieves top 5 relevant best practices from 96-chunk knowledge base
    - Uses FAISS vector similarity search
    - Prevents AI hallucination with verified rules
    - Provides traceable recommendations
    
    Args:
        request: CodeReviewRequest containing the code to review
        
    Returns:
        CodeReviewResponse with:
        - AI review (RAG-enhanced with retrieved best practices)
        - Static analysis results (5 tools)
        - RAG status and best practices count
        
    Raises:
        HTTPException: If validation fails or services are unavailable
    """
    try:
        logger.info(f"Received code review request (length: {len(request.code)} chars)")
        
        # Step 1: Run static analysis (5 tools)
        logger.info("Running static analysis (Pylint, Flake8, Bandit, Radon)...")
        analysis_results = run_static_analysis(request.code)
        logger.info(f"Static analysis completed with {len(analysis_results)} tools")
        
        # Step 2: Retrieve best practices via RAG
        best_practices = []
        best_practices_count = 0
        rag_enabled = True
        try:
            logger.info("Retrieving best practices via RAG...")
            rag_query = "Review Python code quality, readability, errors, structure, performance, security."
            best_practices = retrieve_best_practices(rag_query, k=5)
            best_practices_count = len(best_practices)
            logger.info(f"RAG retrieval completed: {best_practices_count} best practices retrieved")
        except Exception as e:
            logger.warning(f"RAG retrieval failed: {str(e)} - continuing without RAG context")
            rag_enabled = False
        
        # Step 3: Call AI review function (now integrates RAG + static analysis internally)
        logger.info("Generating AI review with RAG-enhanced context...")
        review_result = await review_code(request.code)
        
        logger.info("Level-3 code review completed successfully")
        
        # Step 4: Calculate quality score
        logger.info("Calculating code quality score...")
        total_score, score_breakdown = calculate_code_score(
            static_analysis=analysis_results,
            ai_review=review_result,
            rag_enabled=rag_enabled,
            best_practices_count=best_practices_count
        )
        grade = get_score_grade(total_score)
        score_message = get_score_message(total_score)
        
        # Step 5: Save to history and get statistics
        code_hash = get_code_hash(request.code)
        history_data = save_review_to_history(
            code_hash=code_hash,
            score=total_score,
            breakdown=score_breakdown,
            static_analysis=analysis_results,
            ai_review_length=len(review_result),
            rag_enabled=rag_enabled
        )
        
        # Get improvement insights
        insights = get_improvement_insights()
        history_stats = {
            "total_reviews": history_data["total_reviews"],
            "stats": history_data["stats"],
            "insights": insights
        }
        
        logger.info(f"Code scored: {total_score}/100 (Grade: {grade})")
        
        # Step 6: Return comprehensive response
        return CodeReviewResponse(
            review=review_result,
            analysis=analysis_results,
            rules=best_practices,
            status="success",
            rag_enabled=rag_enabled,
            best_practices_count=best_practices_count,
            score=total_score,
            grade=grade,
            score_breakdown=score_breakdown,
            score_message=score_message,
            history_stats=history_stats
        )
        
    except ValueError as ve:
        logger.error(f"Validation error: {str(ve)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Validation error: {str(ve)}"
        )
    
    except Exception as e:
        logger.error(f"Error during code review: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to review code: {str(e)}"
        )


@app.get("/history")
async def get_history(limit: int = 10):
    """
    Get recent review history.
    
    Args:
        limit: Number of recent reviews to return (default: 10, max: 50)
        
    Returns:
        List of recent reviews with scores and statistics
    """
    limit = min(limit, 50)  # Cap at 50
    history = get_review_history(limit)
    stats = calculate_statistics()
    insights = get_improvement_insights()
    
    return {
        "history": history,
        "stats": stats,
        "insights": insights,
        "count": len(history)
    }


@app.get("/stats")
async def get_statistics():
    """Get overall statistics from review history."""
    stats = calculate_statistics()
    insights = get_improvement_insights()
    
    return {
        "stats": stats,
        "insights": insights
    }


# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
