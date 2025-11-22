# static_analyzer.py
# Static Code Analysis Module for Level-2 AI Code Reviewer
# This module runs multiple static analysis tools on Python code

import os
import sys
import subprocess
import tempfile
import logging
from typing import Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


def run_static_analysis(code: str) -> Dict[str, str]:
    """
    Run comprehensive static analysis on Python code using multiple tools.
    
    This function creates a temporary file with the provided code and runs:
    - pylint: Code quality and PEP 8 compliance
    - flake8: Style guide enforcement
    - bandit: Security vulnerability scanning
    - radon cc: Cyclomatic complexity analysis
    - radon mi: Maintainability index calculation
    
    Args:
        code: Python code string to analyze
        
    Returns:
        dict: Dictionary containing results from all analysis tools
        {
            "pylint": "pylint output",
            "flake8": "flake8 output",
            "bandit": "bandit output",
            "complexity": "radon cc output",
            "maintainability": "radon mi output"
        }
        
    Raises:
        ValueError: If code is empty or invalid
    """
    if not code or code.strip() == "":
        raise ValueError("Code cannot be empty")
    
    # Initialize results dictionary
    results: Dict[str, str] = {
        "pylint": "",
        "flake8": "",
        "bandit": "",
        "complexity": "",
        "maintainability": ""
    }
    
    # Create temporary file path
    temp_file_path: Optional[str] = None
    
    try:
        # Create a temporary file with .py extension
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.py',
            prefix='temp_user_code_',
            delete=False,
            encoding='utf-8'
        ) as temp_file:
            temp_file.write(code)
            temp_file_path = temp_file.name
        
        logger.info(f"Created temporary file: {temp_file_path}")
        
        # Run each static analysis tool
        results["pylint"] = _run_pylint(temp_file_path)
        results["flake8"] = _run_flake8(temp_file_path)
        results["bandit"] = _run_bandit(temp_file_path)
        results["complexity"] = _run_radon_complexity(temp_file_path)
        results["maintainability"] = _run_radon_maintainability(temp_file_path)
        
        logger.info("Static analysis completed successfully")
        
    except Exception as e:
        logger.error(f"Error during static analysis: {str(e)}")
        # Add error information to results
        error_msg = f"Error: {str(e)}"
        for key in results:
            if not results[key]:
                results[key] = error_msg
    
    finally:
        # Always clean up the temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
                logger.info(f"Deleted temporary file: {temp_file_path}")
            except Exception as e:
                logger.warning(f"Failed to delete temporary file: {str(e)}")
    
    return results


def _run_command(command: list, tool_name: str) -> str:
    """
    Execute a command using subprocess and capture output.
    
    Args:
        command: List of command arguments
        tool_name: Name of the tool being run (for logging)
        
    Returns:
        str: Combined stdout and stderr output
    """
    try:
        logger.info(f"Running {tool_name}: {' '.join(command)}")
        
        # Use python -m to run tools as modules
        result = subprocess.run(
            [sys.executable, "-m"] + command,
            capture_output=True,
            text=True,
            timeout=30,  # 30 second timeout
            encoding='utf-8',
            errors='replace'  # Replace invalid characters
        )
        
        # Combine stdout and stderr
        output = ""
        if result.stdout:
            output += result.stdout
        if result.stderr:
            output += "\n" + result.stderr
        
        # If no output, provide status message
        if not output.strip():
            if result.returncode == 0:
                output = f"{tool_name}: No issues found ✓"
            else:
                output = f"{tool_name}: Completed with return code {result.returncode}"
        
        return output.strip()
        
    except subprocess.TimeoutExpired:
        error_msg = f"{tool_name}: Analysis timed out after 30 seconds"
        logger.error(error_msg)
        return error_msg
        
    except FileNotFoundError:
        error_msg = f"{tool_name}: Tool not found. Please ensure it's installed."
        logger.error(error_msg)
        return error_msg
        
    except Exception as e:
        error_msg = f"{tool_name}: Error - {str(e)}"
        logger.error(error_msg)
        return error_msg


def _run_pylint(file_path: str) -> str:
    """
    Run pylint code quality checker.
    
    Args:
        file_path: Path to the Python file to analyze
        
    Returns:
        str: Pylint output
    """
    command = [
        "pylint",
        file_path,
        "--output-format=text",
        "--reports=no",
        "--score=yes"
    ]
    return _run_command(command, "pylint")


def _run_flake8(file_path: str) -> str:
    """
    Run flake8 style guide checker.
    
    Args:
        file_path: Path to the Python file to analyze
        
    Returns:
        str: Flake8 output
    """
    command = [
        "flake8",
        file_path,
        "--max-line-length=100",
        "--statistics"
    ]
    return _run_command(command, "flake8")


def _run_bandit(file_path: str) -> str:
    """
    Run bandit security vulnerability scanner.
    
    Args:
        file_path: Path to the Python file to analyze
        
    Returns:
        str: Bandit output
    """
    command = [
        "bandit",
        file_path,
        "-f",
        "txt",
        "-ll"  # Only show low severity and above
    ]
    return _run_command(command, "bandit")


def _run_radon_complexity(file_path: str) -> str:
    """
    Run radon cyclomatic complexity analyzer.
    
    Args:
        file_path: Path to the Python file to analyze
        
    Returns:
        str: Radon complexity output
    """
    command = [
        "radon",
        "cc",
        file_path,
        "-s",  # Show complexity score
        "-a"   # Show average complexity
    ]
    return _run_command(command, "radon cc")


def _run_radon_maintainability(file_path: str) -> str:
    """
    Run radon maintainability index calculator.
    
    Args:
        file_path: Path to the Python file to analyze
        
    Returns:
        str: Radon maintainability output
    """
    command = [
        "radon",
        "mi",
        file_path,
        "-s"  # Show maintainability index
    ]
    return _run_command(command, "radon mi")


def format_analysis_report(results: Dict[str, str]) -> str:
    """
    Format static analysis results into a readable report.
    
    Args:
        results: Dictionary of analysis results
        
    Returns:
        str: Formatted report string
    """
    report = "=" * 80 + "\n"
    report += "STATIC CODE ANALYSIS REPORT\n"
    report += "=" * 80 + "\n\n"
    
    sections = [
        ("PYLINT - Code Quality", results.get("pylint", "N/A")),
        ("FLAKE8 - Style Guide", results.get("flake8", "N/A")),
        ("BANDIT - Security Scan", results.get("bandit", "N/A")),
        ("RADON - Complexity Analysis", results.get("complexity", "N/A")),
        ("RADON - Maintainability Index", results.get("maintainability", "N/A"))
    ]
    
    for title, content in sections:
        report += f"\n{'─' * 80}\n"
        report += f"{title}\n"
        report += f"{'─' * 80}\n"
        report += content + "\n"
    
    report += "\n" + "=" * 80 + "\n"
    return report


# Example usage and testing
if __name__ == "__main__":
    # Test code with some issues
    test_code = """
def divide(a, b):
    return a / b

result = divide(10, 0)
print(result)

# Using eval (security issue)
user_input = "2 + 2"
eval(user_input)
"""
    
    print("Running static analysis on test code...")
    results = run_static_analysis(test_code)
    
    print(format_analysis_report(results))
