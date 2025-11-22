// script.js
// Frontend JavaScript logic
// This file handles user interactions and API calls to the backend

// API Configuration
const API_BASE_URL = 'http://localhost:8000';
const REVIEW_ENDPOINT = `${API_BASE_URL}/review`;

// UI Element References
let codeInput;
let reviewBtn;
let resultSection;
let aiReviewBox;
let staticAnalysisBox;
let loadingSpinner;
let errorAlert;
let errorMessage;

// Initialize DOM elements when page loads
document.addEventListener('DOMContentLoaded', function() {
    // Get references to all UI elements
    codeInput = document.getElementById('codeInput');
    reviewBtn = document.getElementById('reviewBtn');
    resultSection = document.getElementById('resultSection');
    aiReviewBox = document.getElementById('aiReviewBox');
    staticAnalysisBox = document.getElementById('staticAnalysisBox');
    loadingSpinner = document.getElementById('loadingSpinner');
    errorAlert = document.getElementById('errorAlert');
    errorMessage = document.getElementById('errorMessage');
    
    console.log('AI Code Reviewer Frontend Loaded');
    console.log('API Base URL:', API_BASE_URL);
    
    // Add keyboard shortcut: Ctrl/Cmd + Enter to review
    codeInput.addEventListener('keydown', function(e) {
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            e.preventDefault();
            reviewCode();
        }
    });
});

/**
 * Main function to review code
 * Collects code from textarea, sends to backend, and displays results
 */
async function reviewCode() {
    // Get code from textarea
    const code = codeInput.value.trim();
    
    // Validate input
    if (!code) {
        showError('Please enter some Python code to review');
        codeInput.focus();
        return;
    }
    
    // Hide previous results and errors
    hideError();
    hideResult();
    
    // Show loading state
    showLoading();
    
    try {
        console.log('Sending code to backend for review...');
        console.log('Code length:', code.length, 'characters');
        
        // Send POST request to backend
        const response = await fetch(REVIEW_ENDPOINT, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                code: code
            })
        });
        
        console.log('Response status:', response.status);
        
        // Parse JSON response
        const data = await response.json();
        console.log('Response data:', data);
        
        // Hide loading state
        hideLoading();
        
        // Check if request was successful
        if (response.ok) {
            // Validate response structure
            if (!data.review) {
                showError('Invalid response from server: missing review data');
                console.error('Invalid response:', data);
                return;
            }
            
            // Display AI review and static analysis with scores
            displayResult(data.review, data.analysis, data);
            console.log('Review displayed successfully');
            console.log('Analysis tools:', data.analysis ? Object.keys(data.analysis) : 'none');
            console.log('Score:', data.score, 'Grade:', data.grade);
        } else {
            // Handle validation errors (422) or other HTTP errors
            if (response.status === 422 && data.detail) {
                // Pydantic validation error
                if (Array.isArray(data.detail)) {
                    const errorMsg = data.detail.map(err => err.msg).join('\n');
                    showError(errorMsg);
                } else if (typeof data.detail === 'string') {
                    showError(data.detail);
                } else {
                    showError('Validation error: ' + JSON.stringify(data.detail));
                }
            } else {
                // Other API errors
                const errorMsg = data.detail || data.message || 'Failed to review code';
                showError(errorMsg);
            }
            console.error('API error:', data);
        }
        
    } catch (error) {
        // Handle network or other errors
        hideLoading();
        
        // Check if it's a validation error (422 status)
        if (error.response) {
            const errorData = await error.response.json();
            if (errorData.detail) {
                // Handle Pydantic validation errors
                if (Array.isArray(errorData.detail)) {
                    const errorMessages = errorData.detail.map(err => err.msg).join(', ');
                    showError(errorMessages);
                } else if (typeof errorData.detail === 'string') {
                    showError(errorData.detail);
                } else {
                    showError('Validation error: Please check your input');
                }
            } else {
                showError('Server error occurred');
            }
        } else if (error.name === 'TypeError' && error.message.includes('fetch')) {
            showError('Cannot connect to the backend server. Make sure it\'s running on ' + API_BASE_URL);
        } else if (error.name === 'SyntaxError' && error.message.includes('JSON')) {
            showError('Invalid response from server. Check server logs.');
        } else {
            showError('An unexpected error occurred: ' + error.message);
        }
        
        console.error('Error during code review:', error);
    }
}

/**
 * Display the AI review results with static analysis in separate tabs
 * @param {string} review - The AI-generated review text
 * @param {Object} analysis - Static analysis results from multiple tools
 * @param {Object} fullData - Complete response data including scores
 */
function displayResult(review, analysis = null, fullData = null) {
    console.log('Displaying results...');
    console.log('Review length:', review ? review.length : 0);
    console.log('Analysis tools:', analysis ? Object.keys(analysis).length : 0);
    
    // Create score badge HTML if score data available
    let scoreBadge = '';
    if (fullData && fullData.score !== undefined) {
        const gradeColor = {
            'A': 'success',
            'B': 'primary',
            'C': 'info',
            'D': 'warning',
            'F': 'danger'
        }[fullData.grade] || 'secondary';
        
        scoreBadge = `
            <div class="alert alert-${gradeColor} d-flex justify-content-between align-items-center mb-3">
                <div>
                    <h5 class="mb-1">
                        <i class="bi bi-trophy-fill me-2"></i>
                        Code Quality Score: <strong>${fullData.score}/100</strong> (Grade: ${fullData.grade})
                    </h5>
                    <p class="mb-0">${escapeHtml(fullData.score_message)}</p>
                </div>
                <div class="text-end">
                    <div class="badge bg-white text-${gradeColor} fs-1" style="width: 80px; height: 80px; display: flex; align-items: center; justify-content: center; border-radius: 50%;">
                        ${fullData.grade}
                    </div>
                </div>
            </div>
        `;
        
        // Add score breakdown
        if (fullData.score_breakdown) {
            scoreBadge += '<div class="card mb-3"><div class="card-body"><h6 class="card-title">Score Breakdown</h6><div class="row">';
            const breakdownLabels = {
                'pylint': 'Pylint (15)',
                'flake8': 'Flake8 (10)',
                'bandit': 'Bandit (10)',
                'complexity': 'Complexity (10)',
                'maintainability': 'Maintainability (5)',
                'ai_quality': 'AI Quality (30)',
                'rag_enhancement': 'RAG Enhancement (20)'
            };
            
            for (const [key, value] of Object.entries(fullData.score_breakdown)) {
                const label = breakdownLabels[key] || key;
                scoreBadge += `
                    <div class="col-md-6 mb-2">
                        <div class="d-flex justify-content-between">
                            <span>${label}:</span>
                            <strong>${value}</strong>
                        </div>
                        <div class="progress" style="height: 8px;">
                            <div class="progress-bar" role="progressbar" style="width: ${(value/parseInt(label.match(/\d+/)?.[0] || 100)*100)}%"></div>
                        </div>
                    </div>
                `;
            }
            scoreBadge += '</div></div></div>';
        }
        
        // Add improvement insights
        if (fullData.history_stats && fullData.history_stats.insights) {
            scoreBadge += `
                <div class="card mb-3">
                    <div class="card-body">
                        <h6 class="card-title">
                            <i class="bi bi-graph-up me-2"></i>Improvement Insights
                        </h6>
                        <ul class="mb-0">
                            ${fullData.history_stats.insights.map(insight => `<li>${escapeHtml(insight)}</li>`).join('')}
                        </ul>
                        ${fullData.history_stats.total_reviews > 1 ? `
                            <small class="text-muted mt-2 d-block">
                                Total Reviews: ${fullData.history_stats.total_reviews} | 
                                Average: ${fullData.history_stats.stats.average_score} | 
                                Best: ${fullData.history_stats.stats.best_score}
                            </small>
                        ` : ''}
                    </div>
                </div>
            `;
        }
    }
    
    // Populate AI Review Tab
    if (review && review.trim()) {
        const formattedReview = scoreBadge + formatReview(review);
        aiReviewBox.innerHTML = formattedReview;
    } else {
        aiReviewBox.innerHTML = '<p class="text-warning"><i class="bi bi-exclamation-triangle me-2"></i>No AI review available.</p>';
    }
    
    // Populate Static Analysis Tab
    if (analysis && Object.keys(analysis).length > 0) {
        let staticContent = '';
        
        // Tool icons and names mapping
        const toolConfig = {
            'pylint': { icon: 'bi-check-circle', name: 'Pylint', color: 'primary' },
            'flake8': { icon: 'bi-file-code', name: 'Flake8', color: 'success' },
            'bandit': { icon: 'bi-shield-check', name: 'Bandit Security', color: 'danger' },
            'complexity': { icon: 'bi-graph-up', name: 'Cyclomatic Complexity (Radon)', color: 'warning' },
            'maintainability': { icon: 'bi-speedometer2', name: 'Maintainability Index (Radon)', color: 'info' }
        };
        
        // Display each tool's results
        for (const [tool, result] of Object.entries(analysis)) {
            const config = toolConfig[tool] || { icon: 'bi-terminal', name: tool, color: 'secondary' };
            
            staticContent += `
                <div class="analysis-tool-result mb-3">
                    <h6 class="text-${config.color}">
                        <i class="bi ${config.icon} me-2"></i>${config.name}
                    </h6>
                    <pre class="bg-light p-3 rounded border" style="font-size: 13px; max-height: 300px; overflow-y: auto;">${escapeHtml(result)}</pre>
                </div>
            `;
        }
        
        staticAnalysisBox.innerHTML = staticContent;
        console.log('Static analysis displayed for tools:', Object.keys(analysis).join(', '));
    } else {
        staticAnalysisBox.innerHTML = '<p class="text-muted"><i class="bi bi-info-circle me-2"></i>No static analysis data available.</p>';
        console.log('No static analysis data to display');
    }
    
    // Show the result section with animation
    resultSection.classList.add('show');
    
    // Scroll to results smoothly
    resultSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    
    console.log('Results displayed successfully');
}

/**
 * Format the review text for better display
 * @param {string} review - Raw review text
 * @returns {string} - Formatted HTML
 */
function formatReview(review) {
    // Escape HTML to prevent XSS
    const escaped = escapeHtml(review);
    
    // Convert markdown-style code blocks to HTML
    let formatted = escaped.replace(/```(\w+)?\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>');
    
    // Convert bold text **text** to <strong>
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    // Convert headers ## to styled headers
    formatted = formatted.replace(/^## (.*?)$/gm, '<h6 class="text-primary mt-3 mb-2"><strong>$1</strong></h6>');
    formatted = formatted.replace(/^# (.*?)$/gm, '<h5 class="text-primary mt-3 mb-2"><strong>$1</strong></h5>');
    
    // Add spacing for better readability
    formatted = formatted.replace(/\n\n/g, '<br><br>');
    formatted = formatted.replace(/\n/g, '<br>');
    
    // Highlight specific markers
    formatted = formatted.replace(/✅/g, '<span class="text-success">✅</span>');
    formatted = formatted.replace(/⚠️/g, '<span class="text-warning">⚠️</span>');
    formatted = formatted.replace(/❌/g, '<span class="text-danger">❌</span>');
    formatted = formatted.replace(/🔒/g, '<span class="text-info">🔒</span>');
    formatted = formatted.replace(/📊/g, '<span class="text-primary">📊</span>');
    
    return formatted;
}

/**
 * Escape HTML special characters to prevent XSS
 * @param {string} text - Text to escape
 * @returns {string} - Escaped text
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Clear all inputs and results
 */
function clearAll() {
    // Clear the code input
    codeInput.value = '';
    
    // Hide results and errors
    hideResult();
    hideError();
    
    // Focus back on textarea
    codeInput.focus();
    
    console.log('All fields cleared');
}

/**
 * Copy results from the active tab to clipboard
 */
async function copyActiveTab(event) {
    // Determine which tab is active
    const aiTab = document.getElementById('ai-review');
    const staticTab = document.getElementById('static-analysis');
    
    let resultText = '';
    let tabName = '';
    
    if (aiTab.classList.contains('active') || aiTab.classList.contains('show')) {
        resultText = aiReviewBox.innerText;
        tabName = 'AI Review';
    } else if (staticTab.classList.contains('active') || staticTab.classList.contains('show')) {
        resultText = staticAnalysisBox.innerText;
        tabName = 'Static Analysis';
    }
    
    if (!resultText) {
        showError('No results to copy');
        return;
    }
    
    try {
        let copied = false;
        
        // Method 1: Try modern Clipboard API first
        if (navigator.clipboard && navigator.clipboard.writeText) {
            try {
                await navigator.clipboard.writeText(resultText);
                copied = true;
            } catch (clipboardError) {
                console.log('Clipboard API failed, trying fallback:', clipboardError);
            }
        }
        
        // Method 2: Fallback using textarea + execCommand
        if (!copied) {
            const textarea = document.createElement('textarea');
            textarea.value = resultText;
            textarea.style.position = 'fixed';
            textarea.style.left = '-999999px';
            textarea.style.top = '-999999px';
            textarea.style.opacity = '0';
            document.body.appendChild(textarea);
            textarea.focus();
            textarea.select();
            
            try {
                copied = document.execCommand('copy');
            } catch (execError) {
                console.error('execCommand failed:', execError);
            }
            
            document.body.removeChild(textarea);
        }
        
        if (!copied) {
            throw new Error('All copy methods failed');
        }
        
        // Show success feedback
        const copyBtn = event && event.target ? event.target.closest('button') : null;
        if (copyBtn) {
            const originalHTML = copyBtn.innerHTML;
            copyBtn.innerHTML = '<i class="bi bi-check-circle me-1"></i>Copied!';
            copyBtn.classList.add('btn-success');
            copyBtn.classList.remove('btn-outline-secondary');
            
            // Reset button after 2 seconds
            setTimeout(() => {
                copyBtn.innerHTML = originalHTML;
                copyBtn.classList.remove('btn-success');
                copyBtn.classList.add('btn-outline-secondary');
            }, 2000);
        }
        
        console.log(`${tabName} copied to clipboard successfully`);
        
    } catch (error) {
        console.error('All copy methods failed:', error);
        showError('Copy failed. Please select the text manually and press Ctrl+C.');
    }
}

/**
 * Show error message to user
 * @param {string} message - Error message to display
 */
function showError(message) {
    errorMessage.textContent = message;
    errorAlert.classList.add('show');
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        hideError();
    }, 5000);
}

/**
 * Hide error alert
 */
function hideError() {
    errorAlert.classList.remove('show');
}

/**
 * Show loading spinner and disable button
 */
function showLoading() {
    loadingSpinner.classList.add('show');
    reviewBtn.disabled = true;
    reviewBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Analyzing...';
}

/**
 * Hide loading spinner and enable button
 */
function hideLoading() {
    loadingSpinner.classList.remove('show');
    reviewBtn.disabled = false;
    reviewBtn.innerHTML = '<i class="bi bi-stars me-2"></i>Review Code';
}

/**
 * Hide result section
 */
function hideResult() {
    resultSection.classList.remove('show');
}

// Make functions globally available for onclick handlers
window.reviewCode = reviewCode;
window.clearAll = clearAll;
window.copyActiveTab = copyActiveTab;
window.hideError = hideError;
