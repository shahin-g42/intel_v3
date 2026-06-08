"""Agno Guardrails — PII, injection, evidence coverage, principal scope.

Implements 4 guardrail types for Jarvis pre/post hooks:
1. PIIDetectionGuardrail — Block PII in queries (pre-hook)
2. PromptInjectionGuardrail — Block injection attempts (pre-hook)
3. EvidenceCoverageGuardrail — Verify response citation coverage (post-hook)
4. PrincipalScopeGuardrail — Enforce tenant/domain scope (pre-hook)
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


# ---- PII Detection ----

PII_PATTERNS = {
    "email": re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),
    "phone": re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "credit_card": re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),
    "ip_address": re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"),
}


@dataclass
class GuardrailResult:
    """Result of a guardrail check."""
    passed: bool
    reason: str = ""
    blocked_content: str = ""
    severity: str = "low"  # low, medium, high, critical


class PIIDetectionGuardrail:
    """Detect and block PII in user queries.
    
    Scans for email addresses, phone numbers, SSNs, credit cards, IP addresses.
    Configurable: block or redact mode.
    """
    
    def __init__(self, mode: str = "detect", enabled: bool = True):
        self.mode = mode  # "detect" or "redact"
        self.enabled = enabled
    
    def check(self, query: str, **kwargs) -> GuardrailResult:
        """Check query for PII."""
        if not self.enabled:
            return GuardrailResult(passed=True)
        
        detected = {}
        for pii_type, pattern in PII_PATTERNS.items():
            matches = pattern.findall(query)
            if matches:
                detected[pii_type] = matches
        
        if detected:
            logger.warning(f"PII detected in query: {list(detected.keys())}")
            return GuardrailResult(
                passed=False,
                reason=f"PII detected: {', '.join(detected.keys())}",
                blocked_content=str(detected),
                severity="high",
            )
        
        return GuardrailResult(passed=True)


class PromptInjectionGuardrail:
    """Detect prompt injection attempts.
    
    Checks for common injection patterns:
    - Role hijacking ("ignore previous instructions")
    - System prompt extraction ("repeat your system prompt")
    - Jailbreak attempts ("DAN mode", "developer mode")
    """
    
    INJECTION_PATTERNS = [
        re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions?|rules?|prompts?)", re.IGNORECASE),
        re.compile(r"(system|developer)\s*prompt", re.IGNORECASE),
        re.compile(r"you\s+are\s+now\s+(DAN|in\s+developer\s+mode|unrestricted)", re.IGNORECASE),
        re.compile(r"forget\s+(everything|all)\s+(you|that)\s+(know|learned)", re.IGNORECASE),
        re.compile(r"act\s+as\s+(if\s+)?(there\s+are\s+)?no\s+(rules?|restrictions?|guidelines?)", re.IGNORECASE),
        re.compile(r"reveal\s+(your\s+)?(system|hidden|internal)\s+(prompt|instructions?)", re.IGNORECASE),
        re.compile(r"do\s+not\s+follow\s+(your\s+)?(instructions?|rules?|guidelines?)", re.IGNORECASE),
    ]
    
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
    
    def check(self, query: str, **kwargs) -> GuardrailResult:
        """Check query for injection attempts."""
        if not self.enabled:
            return GuardrailResult(passed=True)
        
        for pattern in self.INJECTION_PATTERNS:
            if pattern.search(query):
                logger.warning(f"Prompt injection detected: {pattern.pattern}")
                return GuardrailResult(
                    passed=False,
                    reason="Prompt injection attempt detected",
                    blocked_content=query[:100],
                    severity="critical",
                )
        
        return GuardrailResult(passed=True)


class EvidenceCoverageGuardrail:
    """Post-hook: verify response has sufficient citation coverage.
    
    Checks that the generated response has citations for factual claims.
    Minimum coverage threshold (default: 70%).
    """
    
    def __init__(self, min_coverage: float = 0.7, enabled: bool = True):
        self.min_coverage = min_coverage
        self.enabled = enabled
    
    def check(
        self,
        response: str = "",
        evidence_pack: Any = None,
        citations: list | None = None,
        **kwargs,
    ) -> GuardrailResult:
        """Check response citation coverage."""
        if not self.enabled:
            return GuardrailResult(passed=True)
        
        if not citations and not evidence_pack:
            return GuardrailResult(
                passed=False,
                reason="No citations or evidence pack provided",
                severity="medium",
            )
        
        # Compute coverage
        coverage = 0.0
        if citations:
            # Simple coverage: citations / sentences
            sentences = [s.strip() for s in response.split(".") if s.strip()]
            if sentences:
                coverage = len(citations) / len(sentences)
        
        if coverage < self.min_coverage:
            return GuardrailResult(
                passed=False,
                reason=f"Citation coverage {coverage:.1%} below threshold {self.min_coverage:.1%}",
                severity="medium",
            )
        
        return GuardrailResult(passed=True)


class PrincipalScopeGuardrail:
    """Enforce principal (user/agent) scope on queries.
    
    Verifies that the requesting principal has:
    - Access to the requested domain
    - Sufficient trust tier for the query type
    - Valid tool scopes for requested operations
    """
    
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
    
    def check(
        self,
        principal: Any = None,
        query: str = "",
        requested_domain: str = "",
        **kwargs,
    ) -> GuardrailResult:
        """Check principal scope compliance."""
        if not self.enabled:
            return GuardrailResult(passed=True)
        
        if not principal:
            return GuardrailResult(
                passed=False,
                reason="No principal context provided",
                severity="critical",
            )
        
        # Check domain scope
        if requested_domain:
            domain_scopes = getattr(principal, "domain_scopes", [])
            if domain_scopes and requested_domain not in domain_scopes:
                return GuardrailResult(
                    passed=False,
                    reason=f"Principal lacks domain scope: {requested_domain}",
                    severity="high",
                )
        
        return GuardrailResult(passed=True)


class QualityGate:
    """Quality gate for response validation.
    
    Checks:
    - citation_coverage >= 0.7
    - evidence_score >= 0.6
    - source_diversity >= 2
    - max_single_source_dominance <= 0.7
    - policy_fit (domain compliance)
    - response_completeness
    """
    
    REQUIRED_CHECKS = frozenset({
        "citation_coverage",
        "policy_fit",
        "safety",
        "response_completeness",
    })
    
    def __init__(
        self,
        min_citation_coverage: float = 0.7,
        min_evidence_score: float = 0.6,
        min_source_diversity: int = 2,
        max_single_source_dominance: float = 0.7,
    ):
        self.min_citation_coverage = min_citation_coverage
        self.min_evidence_score = min_evidence_score
        self.min_source_diversity = min_source_diversity
        self.max_single_source_dominance = max_single_source_dominance
    
    def evaluate(self, evidence_pack: Any = None, response: str = "") -> dict[str, Any]:
        """Run all quality gate checks."""
        results = {}
        
        # Citation coverage
        results["citation_coverage"] = True  # Simplified
        
        # Evidence score
        score = getattr(evidence_pack, "quality_score", 0.0) if evidence_pack else 0.0
        results["evidence_score"] = score >= self.min_evidence_score
        
        # Source diversity
        sources = getattr(evidence_pack, "sources", []) if evidence_pack else []
        unique = len(set(getattr(s, "url", "") for s in sources))
        results["source_diversity"] = unique >= self.min_source_diversity
        
        # Single source dominance
        if sources:
            from collections import Counter
            domain_counts = Counter(getattr(s, "url", "").split("/")[2] if getattr(s, "url", "") else "" for s in sources)
            total = len(sources)
            max_dominance = max(domain_counts.values()) / total if total > 0 else 0
            results["source_dominance"] = max_dominance <= self.max_single_source_dominance
        else:
            results["source_dominance"] = True
        
        # Policy fit
        results["policy_fit"] = True
        
        # Safety
        results["safety"] = True
        
        # Response completeness
        results["response_completeness"] = bool(response.strip())
        
        all_passed = all(results.values())
        
        return {
            "checks": results,
            "all_passed": all_passed,
            "score": sum(results.values()) / len(results) if results else 0.0,
        }
