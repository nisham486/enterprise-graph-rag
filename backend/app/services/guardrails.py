"""Hallucination & Grounding Guardrail Service."""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

from app.core.config import settings
from app.schemas.domain import PolicyChunk
from app.schemas.requests import GuardrailFallback
from app.services.graph_engine import GraphEngine

TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)*")
STOPWORDS = {
    "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
    "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "will", "would", "shall", "should", "can", "could",
    "may", "might", "must", "the", "a", "an", "and", "or", "but", "if", "in",
    "on", "at", "to", "for", "of", "with", "by", "from", "under", "about",
    "into", "any", "all", "this", "that", "these", "those", "it", "its",
}


class GuardrailService:
    """Evaluates semantic grounding and triggers deterministic fallback when evidence is weak."""

    def __init__(self, threshold: float = settings.GROUNDING_THRESHOLD) -> None:
        self.threshold = threshold

    def evaluate(
        self,
        query: str,
        retrieved_hits: List[Tuple[PolicyChunk, float]],
        matched_entities: List[str],
        graph_engine: GraphEngine,
        all_chunks: List[PolicyChunk],
    ) -> Tuple[float, bool, Optional[GuardrailFallback]]:
        """
        Compute grounding_score in [0.0, 1.0].
        Trigger Hallucination Fallback if score < threshold or key query terms
        have no grounded support in the retrieved policy corpus.
        """
        if not retrieved_hits or not all_chunks:
            fallback = GuardrailFallback(
                grounding_score=0.0,
                message=(
                    "The ingested policy corpus does not contain sufficient ground-truth "
                    "evidence to confirm this obligation."
                ),
                missing_entities=self._extract_content_terms(query)[:4],
                suggested_closest_clauses=self._suggest_closest_clauses(all_chunks),
            )
            return 0.0, True, fallback

        q_terms = self._extract_content_terms(query)
        combined_context = " ".join(
            f"{c.section_title} {c.text}".lower() for c, _ in retrieved_hits[:4]
        )
        context_tokens = set(TOKEN_RE.findall(combined_context))

        # Term coverage ratio
        if q_terms:
            covered = sum(1 for t in q_terms if t in context_tokens)
            term_coverage = covered / len(q_terms)
        else:
            term_coverage = 0.0

        top_vec_score = retrieved_hits[0][1]
        entity_bonus = 0.18 if matched_entities else 0.0

        raw_score = 0.55 * term_coverage + 0.35 * min(1.0, top_vec_score * 1.45) + entity_bonus
        grounding_score = round(max(0.0, min(1.0, raw_score)), 2)

        missing_terms = [t for t in q_terms if t not in context_tokens]

        if grounding_score < self.threshold or (not matched_entities and term_coverage < 0.45):
            if grounding_score >= self.threshold:
                grounding_score = round(min(grounding_score, self.threshold - 0.08), 2)
            fallback = GuardrailFallback(
                grounding_score=grounding_score,
                message=(
                    "The ingested policy corpus does not contain sufficient ground-truth "
                    "evidence to confirm this obligation."
                ),
                missing_entities=missing_terms[:5],
                suggested_closest_clauses=self._suggest_closest_clauses(all_chunks),
            )
            return grounding_score, True, fallback

        return grounding_score, False, None

    def _extract_content_terms(self, text: str) -> List[str]:
        tokens = TOKEN_RE.findall(text.lower())
        seen = set()
        terms: List[str] = []
        for tok in tokens:
            if len(tok) > 2 and tok not in STOPWORDS and tok not in seen:
                seen.add(tok)
                terms.append(tok)
        return terms

    def _suggest_closest_clauses(self, all_chunks: List[PolicyChunk]) -> List[str]:
        seen = set()
        suggestions: List[str] = []
        for c in all_chunks:
            label = c.section_title
            if label not in seen:
                seen.add(label)
                suggestions.append(label)
            if len(suggestions) >= 4:
                break
        return suggestions or ["Section 8.4 - Liability Caps", "Section 12.1 - Exceptions"]
