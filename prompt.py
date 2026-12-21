"""Fact-checking engine supporting OpenAI Chat Completions and offline heuristics."""

from __future__ import annotations

import argparse
import os
import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from user_input import input_func

try:
    from openai import OpenAI  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    OpenAI = None

__version__ = "1.0.0"

DEFAULT_MODEL = "gpt-4o-mini"

SAMPLE_CLAIMS = [
    "Water boils at 100 degrees Celsius at standard atmospheric pressure.",
    "The Earth is flat and NASA fakes all satellite photographs.",
    "SHOCKING SECRET: Drinking bleach cures every virus guaranteed 100%!",
    "According to the World Health Organization, vaccines help prevent severe disease.",
]

_SENSATIONAL_TERMS = (
    "shocking",
    "secret",
    "guaranteed",
    "miracle",
    "100% cure",
    "they don't want you to know",
    "fake news",
    "conspiracy",
    "hoax",
    "proven cure",
    "always",
    "never",
)

_ATTRIBUTION_TERMS = (
    "according to",
    "study",
    "research",
    "report",
    "university",
    "journal",
    "who",
    "world health organization",
    "nasa",
    "cdc",
    "peer-reviewed",
    "data",
)

_KNOWN_FACTS = {
    "water boils at 100 degrees celsius": (
        "Likely Accurate",
        0.92,
        "At standard atmospheric pressure (1 atm / sea level), pure water boils at 100°C (212°F).",
    ),
    "earth is flat": (
        "Likely Misleading",
        0.97,
        "Extensive satellite imagery, geodesy, physics, and direct observation confirm Earth is an oblate spheroid.",
    ),
    "drinking bleach cures": (
        "Likely Misleading",
        0.98,
        "Ingesting bleach is toxic and potentially fatal; it does not cure viral infections.",
    ),
}


@dataclass
class FactCheckResult:
    """Structured output returned by `fact_check_detailed`."""

    claim: str
    verdict: str
    confidence: float
    explanation: str
    signals: List[str] = field(default_factory=list)
    provider: str = "offline-heuristic"
    demo_mode: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def format_text(self) -> str:
        lines = [
            f"Verdict: {self.verdict} (confidence: {self.confidence:.0%})",
            f"Provider: {self.provider}",
            f"Explanation: {self.explanation}",
        ]
        if self.signals:
            lines.append("Signals: " + "; ".join(self.signals))
        return "\n".join(lines)


def get_factcheck_capabilities(api_key: Optional[str] = None) -> Dict[str, Any]:
    """Report whether live OpenAI fact-checking is configured."""
    resolved_key = api_key if api_key is not None else os.environ.get("OPENAI_API_KEY", "")
    return {
        "openai_installed": OpenAI is not None,
        "api_key_configured": bool(resolved_key.strip()),
        "live_openai_ready": OpenAI is not None and bool(resolved_key.strip()),
        "default_model": os.environ.get("OPENAI_MODEL", DEFAULT_MODEL),
    }


def _heuristic_fact_check(claim: str) -> FactCheckResult:
    """Deterministic offline heuristic analyzer for claims when no API key is set."""
    lowered = claim.lower()
    signals: List[str] = []

    for phrase, (verdict, conf, explanation) in _KNOWN_FACTS.items():
        if phrase in lowered:
            signals.append(f"Matched known reference pattern: '{phrase}'")
            return FactCheckResult(
                claim=claim,
                verdict=verdict,
                confidence=conf,
                explanation=explanation,
                signals=signals,
                provider="offline-heuristic",
                demo_mode=True,
            )

    score = 0.50
    sensational_hits = [t for t in _SENSATIONAL_TERMS if t in lowered]
    if sensational_hits:
        score -= min(0.30, 0.12 * len(sensational_hits))
        signals.append(f"Sensational/absolute language: {', '.join(sensational_hits[:4])}")

    if re.search(r"!{1,}", claim):
        score -= 0.08
        signals.append("Uses exclamation mark(s) typical of clickbait")

    words = claim.split()
    all_caps = [w for w in words if len(w) > 3 and w.isupper()]
    if all_caps:
        score -= 0.08
        signals.append(f"ALL-CAPS emphasis detected: {', '.join(all_caps[:3])}")

    attribution_hits = [t for t in _ATTRIBUTION_TERMS if t in lowered]
    if attribution_hits:
        score += min(0.25, 0.10 * len(attribution_hits))
        signals.append(f"Source/evidence cue(s): {', '.join(attribution_hits[:4])}")

    if re.search(r"https?://", claim):
        score += 0.08
        signals.append("Includes external URL reference")

    score = max(0.10, min(0.90, score))

    if score <= 0.35:
        verdict = "Likely Misleading"
        explanation = (
            "Heuristic analysis detected strong sensational or absolute wording without "
            "verifiable attribution. Cross-check against primary sources."
        )
    elif score >= 0.65:
        verdict = "Likely Accurate"
        explanation = (
            "Heuristic analysis found neutral phrasing and source/evidence cues. "
            "Verify cited sources directly for high-stakes claims."
        )
    else:
        verdict = "Needs Verification"
        explanation = (
            "Insufficient automated signals to confirm or refute this claim offline. "
            "Configure OPENAI_API_KEY or check authoritative references."
        )

    return FactCheckResult(
        claim=claim,
        verdict=verdict,
        confidence=round(score, 2),
        explanation=explanation,
        signals=signals,
        provider="offline-heuristic",
        demo_mode=True,
    )


def fact_check_detailed(
    text_to_check: str,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    client: Any = None,
) -> FactCheckResult:
    """Fact-check a claim using OpenAI Chat Completions, or offline heuristics."""
    claim = (text_to_check or "").strip()
    if not claim:
        raise ValueError("Claim text cannot be empty.")

    resolved_key = (api_key if api_key is not None else os.environ.get("OPENAI_API_KEY", "")).strip()
    resolved_model = (model or os.environ.get("OPENAI_MODEL", DEFAULT_MODEL)).strip()

    use_openai = client is not None or (OpenAI is not None and bool(resolved_key))
    if not use_openai:
        return _heuristic_fact_check(claim)

    oa_client = client if client is not None else OpenAI(api_key=resolved_key)
    prompt = (
        f'Fact-check the following claim:\n\n"{claim}"\n\n'
        "Respond with a clear verdict (Likely Accurate, Likely Misleading, or Needs Verification) "
        "followed by a concise explanation with relevant evidence."
    )

    response = oa_client.chat.completions.create(
        model=resolved_model,
        messages=[
            {"role": "system", "content": "You are a careful, neutral fact-checking assistant."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=500,
    )
    content = (response.choices[0].message.content or "").strip()
    lowered = content.lower()
    if "likely misleading" in lowered or "false" in lowered or "inaccurate" in lowered:
        verdict = "Likely Misleading"
        confidence = 0.80
    elif "likely accurate" in lowered or "true" in lowered or "accurate" in lowered:
        verdict = "Likely Accurate"
        confidence = 0.80
    else:
        verdict = "Needs Verification"
        confidence = 0.55

    return FactCheckResult(
        claim=claim,
        verdict=verdict,
        confidence=confidence,
        explanation=content,
        signals=[f"Analyzed with OpenAI model '{resolved_model}'"],
        provider=f"openai:{resolved_model}",
        demo_mode=False,
    )


def fact_check(
    text_to_check: str,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    client: Any = None,
) -> str:
    """Backward-compatible wrapper returning a formatted fact-check report string."""
    return fact_check_detailed(
        text_to_check=text_to_check,
        api_key=api_key,
        model=model,
        client=client,
    ).format_text()


def main() -> None:
    parser = argparse.ArgumentParser(description="Fact-check text or image claims.")
    parser.add_argument("--text", help="Text claim to fact-check.")
    parser.add_argument("--image", help="Path to an image containing text to extract and check.")
    parser.add_argument("--demo", action="store_true", help="Run offline demo on a sample claim.")
    args = parser.parse_args()

    if args.demo:
        claim = SAMPLE_CLAIMS[0]
        print(f"Demo Claim: {claim}\n")
        print(fact_check(claim))
        return

    if args.text:
        print(fact_check(args.text))
        return

    if args.image:
        from image_to_text import image_to_text

        extracted = image_to_text(args.image)
        print(f"Extracted Text:\n{extracted}\n")
        print(fact_check(extracted))
        return

    text_to_check = input_func()
    print("\nFact-check Result:")
    print(fact_check(text_to_check))


if __name__ == "__main__":
    main()
