import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List

from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
MODEL = "qwen2.5:14b"  # strong instruction-following for structured output


@dataclass
class CVRewriteAgent:
    """
    Two-pass agent:
      Pass 1 (analyze): gap analysis between CV and JD, emits structured JSON.
      Pass 2 (rewrite): rewrites CV sections using the analysis as a plan.
    """

    model: str = MODEL

    def _complete(
        self,
        system: str,
        user: str,
        temperature: float = 0.3,
        max_tokens: int = 4096,
        json_mode: bool = False,
    ) -> str:
        kwargs = dict(
            model=self.model,
            temperature=temperature,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        return (
            client.chat.completions.create(**kwargs).choices[0].message.content.strip()
        )

    @staticmethod
    def _parse_json(raw: str) -> dict:
        """Extract JSON from model output, handling markdown fences and preamble."""
        # strip ```json ... ``` wrappers
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # grab the outermost { ... } block
            m = re.search(r"\{[\s\S]*\}", cleaned)
            if m:
                return json.loads(m.group(0))
            raise ValueError(f"No valid JSON found in model output: {raw[:200]}")

    def analyze(self, cv_text: str, job: Dict[str, str]) -> Dict[str, Any]:
        """Pass 1: structured gap analysis."""
        system = (
            "You are an ATS optimization specialist. You output ONLY valid JSON, "
            "no markdown, no commentary, no preamble."
        )
        user = f"""Analyze this CV against the job description.

Return JSON matching this exact schema:
{{
  "verdict": "Strong Fit" | "Good Fit" | "Needs Repositioning" | "Poor Fit",
  "confidence": 0.0-1.0,
  "gaps": [
    {{
      "section": "experience|skills|summary|projects|education",
      "issue": "what's wrong or missing",
      "fix": "specific actionable change",
      "priority": "high|medium|low"
    }}
  ],
  "missing_keywords": ["keyword1", "keyword2"],
  "narrative_angle": "one sentence: the story this CV should tell for this role"
}}

JOB TITLE: {job.get('title_raw', '')}
JOB DESCRIPTION:
{job.get('description', '')[:4000]}

CV:
{cv_text[:6000]}"""

        raw = self._complete(
            system, user, temperature=0.2, max_tokens=2048, json_mode=True
        )
        data = self._parse_json(raw)

        # validate required keys, don't silently swallow schema mismatches
        for key in ("verdict", "confidence", "gaps", "missing_keywords"):
            if key not in data:
                raise KeyError(f"Model output missing required key: '{key}'")
        data["confidence"] = max(0.0, min(1.0, float(data["confidence"])))
        return data

    def rewrite(
        self, cv_text: str, job: Dict[str, str], analysis: Dict[str, Any]
    ) -> str:
        """Pass 2: rewrite the CV using the analysis as a plan."""
        system = (
            "You are a professional resume writer. Rewrite the candidate's CV "
            "to align with the target role. Preserve all factual content — "
            "do not invent experience, metrics, or skills the candidate doesn't have. "
            "Reorder, rephrase, and emphasize to maximize relevance."
        )

        # feed the analysis as a concrete editing plan
        gaps_block = json.dumps(analysis["gaps"], indent=2)
        user = f"""Rewrite this CV for the target role below.

EDITING PLAN (from gap analysis):
- Narrative angle: {analysis.get('narrative_angle', 'N/A')}
- Missing keywords to weave in where truthful: {', '.join(analysis.get('missing_keywords', []))}
- Gaps to address:
{gaps_block}

TARGET ROLE: {job.get('title_raw', '')}
JOB DESCRIPTION (excerpt):
{job.get('description', '')[:3000]}

ORIGINAL CV:
{cv_text}

Output the complete rewritten CV in clean markdown. No commentary before or after."""

        return self._complete(system, user, temperature=0.4, max_tokens=4096)

    def run(self, cv_text: str, job: Dict[str, str]) -> Dict[str, Any]:
        """Full pipeline: analyze then rewrite."""
        analysis = self.analyze(cv_text, job)
        rewritten_cv = self.rewrite(cv_text, job, analysis)
        return {"analysis": analysis, "rewritten_cv": rewritten_cv}
