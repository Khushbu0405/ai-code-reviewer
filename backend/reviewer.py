# reviewer.py
# AI Code Review Logic - Level-3 with RAG Integration
# This file contains the core code review functionality with Retrieval-Augmented Generation

import os
import json
from typing import Optional, Dict, Any, List
import logging
import httpx
from httpx import AsyncClient, TimeoutException, RequestError
from dotenv import load_dotenv
from static_analyzer import run_static_analysis, format_analysis_report
from rag_retriever import retrieve_best_practices

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)


# Configuration - Replace with your actual API keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "sk-placeholder-your-openai-api-key-here")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "placeholder-your-gemini-api-key-here")

# Choose which API to use (set to "openai" or "gemini")
AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini")

# API Endpoints
OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

# Timeout settings (in seconds)
API_TIMEOUT = 30.0


async def review_code(code: str) -> str:
    """
    Review Python code using AI with RAG and integrated static analysis (Level-3).
    
    This is the main entry point for code review functionality.
    It performs static analysis, retrieves relevant best practices via RAG,
    validates syntax, and sends everything to AI.
    
    Args:
        code: Python code string to review
        
    Returns:
        str: Comprehensive AI-generated code review with RAG and static analysis
        
    Raises:
        ValueError: If code is invalid or empty
        Exception: If AI API call fails
    """
    if not code or code.strip() == "":
        raise ValueError("Code cannot be empty")
    
    logger.info("Starting Level-3 code review with RAG + static analysis")
    
    # Step 1: Run static analysis tools
    static_analysis: Dict[str, str] = {}
    try:
        logger.info("Running static analysis tools...")
        static_analysis = run_static_analysis(code)
        logger.info("Static analysis completed successfully")
    except Exception as e:
        logger.warning(f"Static analysis failed: {str(e)}")
        static_analysis = {
            "pylint": "Analysis failed",
            "flake8": "Analysis failed",
            "bandit": "Analysis failed",
            "complexity": "Analysis failed",
            "maintainability": "Analysis failed"
        }
    
    # Step 2: Retrieve relevant best practices via RAG
    best_practices: List[str] = []
    try:
        logger.info("Retrieving best practices via RAG...")
        rag_query = "Review Python code quality, readability, errors, structure, performance, security."
        best_practices = retrieve_best_practices(rag_query, k=5)
        logger.info(f"Retrieved {len(best_practices)} best practice rules from knowledge base")
    except Exception as e:
        logger.warning(f"RAG retrieval failed: {str(e)}")
        # Continue without RAG context
        best_practices = []
    
    # Step 3: Validate Python syntax
    is_valid, error_msg = validate_python_syntax(code)
    if not is_valid:
        logger.warning(f"Syntax validation failed: {error_msg}")
        # Continue anyway - let AI review the syntax errors too
    
    # Step 4: Create RAG-enhanced prompt with static analysis
    prompt = create_rag_enhanced_prompt(code, static_analysis, best_practices)
    
    try:
        logger.info(f"Using AI provider: {AI_PROVIDER}")
        
        if AI_PROVIDER.lower() == "openai":
            review = await review_with_openai(code, prompt)
        elif AI_PROVIDER.lower() == "gemini":
            review = await review_with_gemini(code, prompt)
        else:
            raise ValueError(f"Unknown AI provider: {AI_PROVIDER}. Use 'openai' or 'gemini'")
        
        logger.info("Level-3 code review completed successfully")
        return review
        
    except TimeoutException:
        logger.error("AI API request timed out")
        raise Exception(f"AI API request timed out after {API_TIMEOUT} seconds")
    except RequestError as e:
        logger.error(f"Network error during AI API call: {str(e)}")
        raise Exception(f"Network error: Unable to reach AI service")
    except Exception as e:
        logger.error(f"AI API error: {str(e)}")
        raise Exception(f"Failed to get AI review: {str(e)}")


def create_rag_enhanced_prompt(code: str, static_analysis: Dict[str, str], best_practices: List[str]) -> str:
    """
    Create a RAG-enhanced prompt for AI code review with static analysis and best practices (Level-3).
    
    Args:
        code: Python code to review
        static_analysis: Dictionary containing results from static analysis tools
        best_practices: List of relevant best practice rules retrieved from knowledge base
        
    Returns:
        str: Formatted prompt for the AI with RAG context and static analysis
    """
    # Format best practices for prompt
    if best_practices:
        practices_text = "\n\n".join([f"RULE {i+1}:\n{practice}" for i, practice in enumerate(best_practices)])
    else:
        practices_text = "No specific rules retrieved. Use general Python best practices."
    
    prompt = f"""You are a Senior Python Code Reviewer using Retrieval-Augmented Generation.

You will receive:
- User code
- Static analysis reports from professional tools
- Relevant Python best practice rules (retrieved via vector database)

CRITICAL INSTRUCTIONS:
- Only use the information in the retrieved rules below
- Do NOT hallucinate or make up best practices
- Your feedback must strictly follow: PEP 8, Google Style Guide, Clean Code principles, Security guidelines
- All recommendations must be traceable to either the retrieved rules or static analysis

=== RETRIEVED BEST PRACTICES (from Knowledge Base) ===

{practices_text}

=== USER CODE ===
```python
{code}
```

=== STATIC ANALYSIS REPORTS ===

PYLINT (Code Quality & PEP 8):
{static_analysis.get('pylint', 'N/A')}

FLAKE8 (Style Guide Enforcement):
{static_analysis.get('flake8', 'N/A')}

BANDIT (Security Vulnerability Scan):
{static_analysis.get('bandit', 'N/A')}

RADON COMPLEXITY:
{static_analysis.get('complexity', 'N/A')}

RADON MAINTAINABILITY INDEX:
{static_analysis.get('maintainability', 'N/A')}

=== REQUIRED OUTPUT FORMAT ===

Please respond in exactly this format:

### Retrieved Best Practices Used
<List which specific rules from above you applied and why>

### Analysis Summary (Merged: Pylint + Flake8 + Bandit + Radon)
<Provide a comprehensive summary merging all static tool findings>
<Highlight the most critical issues that need immediate attention>

### Professional Review
<Provide detailed reasoning combining:>
- Retrieved best practice rules
- Static analysis findings
- Your expert insights
<Include specific line numbers and code examples where applicable>

### Improved Code (Final, Corrected)
```python
<Provide the complete, corrected Python code>
<Ensure all issues are fixed: style, security, complexity, maintainability>
<Add docstrings, type hints, and comments where needed>
```

Please provide your comprehensive RAG-enhanced review:"""
    
    return prompt


def create_enhanced_review_prompt(code: str, static_analysis: Dict[str, str]) -> str:
    """
    Create an enhanced prompt for AI code review with static analysis results (Level-2).
    
    Args:
        code: Python code to review
        static_analysis: Dictionary containing results from static analysis tools
        
    Returns:
        str: Formatted prompt for the AI with integrated static analysis
    """
    prompt = f"""You are a Senior Python Code Reviewer.

You will receive:
1. User Python code
2. Static analysis results from professional tools:
   - pylint (code quality & PEP 8)
   - flake8 (style guide)
   - bandit (security vulnerabilities)
   - radon (complexity & maintainability)

Your job:
- Merge all findings from static tools + your own reasoning
- Explain the issues clearly in a professional tone
- Provide a detailed structured review

=== USER CODE ===
```python
{code}
```

=== STATIC ANALYSIS RESULTS ===

PYLINT (Code Quality):
{static_analysis.get('pylint', 'N/A')}

FLAKE8 (Style Guide):
{static_analysis.get('flake8', 'N/A')}

BANDIT (Security Scan):
{static_analysis.get('bandit', 'N/A')}

RADON COMPLEXITY:
{static_analysis.get('complexity', 'N/A')}

RADON MAINTAINABILITY:
{static_analysis.get('maintainability', 'N/A')}

=== REQUESTED OUTPUT FORMAT ===

Please respond in the following format:

### Static Analysis Summary
<Provide a brief summary of the key findings from pylint, flake8, bandit, and radon>

### Issues & Recommendations
<Provide a combined analysis merging static tool findings with your expert insights>
<Include:>
- Critical bugs that need immediate fixing
- Code quality issues and how to improve them
- Security vulnerabilities and mitigation strategies
- Complexity issues and refactoring suggestions
- Performance optimizations

### Improved Code
```python
<Provide the final improved and corrected Python code>
<Make sure it addresses all the issues mentioned>
```

Please provide your comprehensive review:"""
    
    return prompt


def create_review_prompt(code: str) -> str:
    """
    Create a basic prompt for AI code review (Level-1 - kept for compatibility).
    
    Args:
        code: Python code to review
        
    Returns:
        str: Formatted prompt for the AI
    """
    prompt = f"""You are a professional Python code reviewer. 
Identify bugs, suggest improvements, and return a fixed version.

Analyze the following Python code and provide:
1. **Bugs Found**: List any bugs, errors, or potential issues
2. **Improvements**: Suggest code quality improvements, best practices, and optimizations
3. **Security**: Identify any security vulnerabilities
4. **Fixed Code**: Provide a corrected and improved version of the code

Code to review:
```python
{code}
```

Please provide a comprehensive review with clear sections."""
    
    return prompt


def get_system_prompt() -> str:
    """
    Get the RAG-enhanced system prompt for the AI model (Level-3).
    
    Returns:
        str: System prompt defining the AI's role with RAG capabilities
    """
    return """You are a Senior Python Code Reviewer with Retrieval-Augmented Generation capabilities.

Your expertise includes:
- Code quality and best practices (PEP 8, Google Style Guide)
- Security vulnerability detection and mitigation
- Performance optimization and complexity reduction
- Static analysis tool interpretation (Pylint, Flake8, Bandit, Radon)
- Clean Code principles and software craftsmanship

Your approach:
- Use ONLY the retrieved best practice rules provided in the prompt
- Do NOT hallucinate or invent guidelines not present in the retrieved rules
- Merge static analysis findings with retrieved best practices
- Provide actionable, traceable recommendations
- Reference specific rules and tool findings in your review

Your reviews must be:
- Clear and actionable with specific line numbers
- Professional and constructive in tone
- Comprehensive yet concise
- Focused on practical improvements
- Backed by static analysis data AND retrieved knowledge base rules

Always provide exactly these sections:
1. Retrieved Best Practices Used
2. Analysis Summary (Merged: Pylint + Flake8 + Bandit + Radon)
3. Professional Review
4. Improved Code (Final, Corrected)

Remember: Your credibility comes from using verified best practices, not making up advice."""


async def review_with_openai(code: str, prompt: str) -> str:
    """
    Get code review using OpenAI API (GPT-4 or GPT-3.5) via async HTTP request
    
    Args:
        code: The original code being reviewed
        prompt: The review prompt with code
        
    Returns:
        str: AI-generated review
        
    Raises:
        Exception: If API call fails
    """
    if OPENAI_API_KEY.startswith("sk-placeholder") or OPENAI_API_KEY == "your-openai-api-key-here":
        logger.warning("OpenAI API key is not configured")
        return get_placeholder_review("OpenAI", code)
    
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "gpt-3.5-turbo",  # Use "gpt-4" for better results (more expensive)
        "messages": [
            {"role": "system", "content": get_system_prompt()},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 2000
    }
    
    try:
        async with AsyncClient(timeout=API_TIMEOUT) as client:
            logger.info("Sending request to OpenAI API...")
            response = await client.post(OPENAI_API_URL, headers=headers, json=payload)
            
            if response.status_code != 200:
                error_msg = f"OpenAI API returned status {response.status_code}"
                try:
                    error_data = response.json()
                    error_msg += f": {error_data.get('error', {}).get('message', 'Unknown error')}"
                except:
                    error_msg += f": {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            data = response.json()
            review = data["choices"][0]["message"]["content"]
            logger.info("Successfully received response from OpenAI")
            return review
            
    except TimeoutException:
        logger.error("OpenAI API request timed out")
        raise
    except RequestError as e:
        logger.error(f"Network error calling OpenAI: {str(e)}")
        raise
    except KeyError as e:
        logger.error(f"Unexpected response format from OpenAI: {str(e)}")
        raise Exception(f"Invalid response format from OpenAI API")
    except Exception as e:
        logger.error(f"OpenAI API error: {str(e)}")
        raise Exception(f"OpenAI API failed: {str(e)}")


async def review_with_gemini(code: str, prompt: str) -> str:
    """
    Get code review using Google Gemini API
    
    Args:
        code: The original code being reviewed
        prompt: The review prompt with code
        
    Returns:
        str: AI-generated review
        
    Raises:
        Exception: If API call fails
    """
    if GEMINI_API_KEY.startswith("placeholder") or GEMINI_API_KEY == "your-gemini-api-key-here":
        logger.warning("Gemini API key is not configured")
        return get_placeholder_review("Gemini", code)
    
    # Gemini API URL with API key as query parameter
    url = f"{GEMINI_API_URL}?key={GEMINI_API_KEY}"
    
    headers = {
        "Content-Type": "application/json"
    }
    
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 2048,
            "topP": 0.95,
        }
    }
    
    try:
        async with AsyncClient(timeout=API_TIMEOUT) as client:
            logger.info("Sending request to Gemini API...")
            response = await client.post(url, headers=headers, json=payload)
            
            if response.status_code != 200:
                error_msg = f"Gemini API returned status {response.status_code}"
                try:
                    error_data = response.json()
                    error_msg += f": {error_data.get('error', {}).get('message', 'Unknown error')}"
                except:
                    error_msg += f": {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            data = response.json()
            
            # Debug: Log the response structure
            logger.info(f"Gemini response structure: {list(data.keys())}")
            if "candidates" in data:
                logger.info(f"Candidates[0] keys: {list(data['candidates'][0].keys())}")
                if "content" in data["candidates"][0]:
                    logger.info(f"Content keys: {list(data['candidates'][0]['content'].keys())}")
            
            # Try to extract text from different possible response formats
            try:
                # Format 1: Standard format with parts
                review = data["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError):
                try:
                    # Format 2: Direct text in content
                    review = data["candidates"][0]["content"]["text"]
                except (KeyError, IndexError):
                    try:
                        # Format 3: Text directly in candidate
                        review = data["candidates"][0]["text"]
                    except (KeyError, IndexError):
                        # Log the full response for debugging
                        logger.error(f"Full Gemini response: {data}")
                        raise KeyError("Could not find text in Gemini response")
            
            logger.info("Successfully received response from Gemini")
            return review
            
    except TimeoutException:
        logger.error("Gemini API request timed out")
        raise
    except RequestError as e:
        logger.error(f"Network error calling Gemini: {str(e)}")
        raise
    except KeyError as e:
        logger.error(f"Unexpected response format from Gemini: {str(e)}")
        raise Exception(f"Invalid response format from Gemini API")
    except Exception as e:
        logger.error(f"Gemini API error: {str(e)}")
        raise Exception(f"Gemini API failed: {str(e)}")


def get_placeholder_review(provider: str, code: str) -> str:
    """
    Generate a placeholder review when API is not configured
    
    Args:
        provider: Name of the AI provider (OpenAI or Gemini)
        code: The code being reviewed
        
    Returns:
        str: Placeholder review with setup instructions
    """
    code_preview = code[:100] + "..." if len(code) > 100 else code
    
    return f"""WARNING: [{provider} API Not Configured]

The {provider} API key is not set up. This is a placeholder response.

**To configure {provider}:**
1. Get your API key from:
   - OpenAI: https://platform.openai.com/api-keys
   - Gemini: https://makersuite.google.com/app/apikey

2. Set the environment variable:
   - Add to .env file: {provider.upper()}_API_KEY=your-actual-key-here
   - Or set in system: export {provider.upper()}_API_KEY=your-key

3. Install dependencies:
   - pip install httpx (already in requirements.txt)

4. Restart the server

---

**Sample Review for Demo Purposes:**

Code Analyzed:
```python
{code_preview}
```

**Strengths:**
- Code structure appears organized
- Variable names are descriptive

**Potential Improvements:**
- Add comprehensive docstrings to all functions
- Implement error handling for edge cases
- Add type hints for better code documentation
- Consider input validation

**Security Considerations:**
- Validate and sanitize all user inputs
- Avoid using eval() or exec() with user data
- Use parameterized queries for database operations

📊 **Performance Tips:**
- Use list comprehensions for better performance
- Consider caching repeated calculations
- Profile code to identify bottlenecks

**Note:** This is a mock review. Configure the API for actual AI-powered analysis."""


def validate_python_syntax(code: str) -> tuple[bool, Optional[str]]:
    """
    Validate Python syntax before sending to AI
    
    Args:
        code: Python code string
        
    Returns:
        tuple: (is_valid, error_message)
    """
    try:
        compile(code, '<string>', 'exec')
        return True, None
    except SyntaxError as e:
        return False, f"Syntax error at line {e.lineno}: {e.msg}"
    except Exception as e:
        return False, f"Validation error: {str(e)}"
