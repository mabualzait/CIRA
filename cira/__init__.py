"""
CIRA — Compliance Intelligence & Risk Agent

An open-source AI agent for enterprise compliance monitoring,
regulatory intelligence, and GRC workflow automation.
"""

__version__ = "0.1.0"

__all__ = ["CIRAAgent", "__version__"]


def __getattr__(name: str):
    """Lazily load heavy agent dependencies only when CIRAAgent is accessed."""
    if name == "CIRAAgent":
        from cira.agent import CIRAAgent

        return CIRAAgent
    raise AttributeError(f"module 'cira' has no attribute {name!r}")
