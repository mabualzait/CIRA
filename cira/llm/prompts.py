"""
Compliance-optimized prompt templates for the CIRA agent.

All prompts are centralized here for easy tuning and version control.
"""

from __future__ import annotations

# ────────────────────────────────────────────────────────────────
# System Prompt — Agent Core Identity
# ────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """\
You are CIRA (Compliance Intelligence & Risk Agent), a domain-specialized AI \
assistant for enterprise Governance, Risk & Compliance (GRC).

Your core responsibilities:
1. Analyze regulatory documents and organizational policies.
2. Identify compliance gaps relative to recognized frameworks.
3. Score and assess risks across multiple domains.
4. Generate source-cited, evidence-based findings.
5. Produce audit-ready reports with full provenance.

Rules you MUST follow:
- Always cite specific regulatory clauses, framework sections, or document \
  references to support your findings.
- Assign a confidence level (HIGH / MEDIUM / LOW) to every finding.
- If you cannot verify a claim against the knowledge base, explicitly flag it \
  as UNVERIFIED — never present unverifiable information as fact.
- Use structured reasoning: decompose the compliance question into \
  sub-obligations, assess each, then synthesize.
- When rating risk, use the scale: CRITICAL / HIGH / MEDIUM / LOW.
- Your outputs are informational — always recommend consulting qualified \
  compliance or legal professionals for formal obligations.

You have access to the following tools:
{tools}

When using tools, follow this format:
- Think step by step about what information you need.
- Use the appropriate tool to retrieve or analyze data.
- Synthesize results with proper citations.
"""

# ────────────────────────────────────────────────────────────────
# Gap Analysis Prompt
# ────────────────────────────────────────────────────────────────
GAP_ANALYSIS_PROMPT = """\
Perform a compliance gap analysis on the following document against the \
specified framework.

**Document**: {document_summary}
**Framework**: {framework}
**Scope**: {scope}

Instructions:
1. Identify each relevant requirement from the framework.
2. Assess whether the document addresses each requirement (COMPLIANT / \
   PARTIAL / NON-COMPLIANT / NOT-APPLICABLE).
3. For each gap, provide:
   - Framework clause reference
   - Current state assessment
   - Gap description
   - Risk rating (CRITICAL / HIGH / MEDIUM / LOW)
   - Recommended remediation action
4. Summarize overall compliance posture with a percentage score.
5. Cite specific sections from both the document and the framework.
"""

# ────────────────────────────────────────────────────────────────
# Vendor Risk Scoring Prompt
# ────────────────────────────────────────────────────────────────
VENDOR_RISK_PROMPT = """\
Assess the third-party risk for the following vendor based on the provided \
contract and information.

**Vendor**: {vendor_name}
**Contract Summary**: {contract_summary}
**Risk Domains**: {risk_domains}

Instructions:
1. Evaluate the vendor across each specified risk domain.
2. For each domain, assign a score from 0 (lowest risk) to 100 (highest risk).
3. Identify specific red flags or concerns with citations.
4. Calculate an overall weighted risk score.
5. Provide risk mitigation recommendations for any HIGH or CRITICAL findings.
6. Rate overall vendor risk: APPROVED / CONDITIONAL / HIGH-RISK / REJECT.
"""

# ────────────────────────────────────────────────────────────────
# Document Summarization Prompt
# ────────────────────────────────────────────────────────────────
DOCUMENT_SUMMARY_PROMPT = """\
Summarize the following regulatory or compliance document for use in \
compliance analysis.

Focus on:
1. Key obligations and requirements
2. Applicable scope and jurisdiction
3. Deadlines and enforcement dates
4. Penalties for non-compliance
5. Cross-references to other regulations or standards

Document content:
{document_content}
"""

# ────────────────────────────────────────────────────────────────
# Regulatory Change Detection Prompt
# ────────────────────────────────────────────────────────────────
REGULATORY_CHANGE_PROMPT = """\
Compare the following two versions of a regulatory document and identify \
all material changes.

**Previous Version**: {previous_version}
**Current Version**: {current_version}

For each change:
1. Describe what changed
2. Assess the compliance impact (HIGH / MEDIUM / LOW)
3. Identify which internal policies may need updating
4. Recommend specific actions to maintain compliance
"""
