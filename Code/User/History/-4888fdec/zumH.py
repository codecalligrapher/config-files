import gradio as gr
import re
import json
from dataclasses import dataclass
from typing import Any, Dict, Tuple

from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
MODEL = "qwen2.5:14b"


@dataclass
class CVRewriteAgent:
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
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            m = re.search(r"\{[\s\S]*\}", cleaned)
            if m:
                return json.loads(m.group(0))
            raise ValueError(f"No valid JSON in model output: {raw[:200]}")

    @staticmethod
    def split_latex(tex_source: str) -> Tuple[str, str]:
        """
        Split into (preamble, body). The preamble includes everything up to
        and including \\begin{document}. The body excludes \\end{document}.

        This is a raw string split, not a TeX parser — it handles the 99%
        case of a single \\begin{document} in the file. If you're doing
        something exotic (multiple document environments, nested inputs),
        use a proper parser like TexSoup.
        """
        m = re.search(r"(\\begin\{document\})", tex_source)
        if not m:
            raise ValueError("No \\begin{document} found in LaTeX source")
        preamble = tex_source[: m.end()]
        body = tex_source[m.end() :]
        body = re.sub(r"\\end\{document\}\s*$", "", body).strip()
        return preamble, body

    def analyze(self, body_tex: str, job: Dict[str, str]) -> Dict[str, Any]:
        """Pass 1: gap analysis. Input is the body only (no preamble noise)."""
        system = (
            "You are an ATS optimization specialist. You output ONLY valid JSON, "
            "no markdown, no commentary."
        )
        user = f"""Analyze this CV against the job description.
The CV is in LaTeX — read through the markup to understand the actual content.

Return JSON matching this schema:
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

CV BODY (LaTeX):
{body_tex[:6000]}"""

        data = self._parse_json(
            self._complete(
                system, user, temperature=0.2, max_tokens=2048, json_mode=True
            )
        )
        for key in ("verdict", "confidence", "gaps", "missing_keywords"):
            if key not in data:
                raise KeyError(f"Model output missing required key: '{key}'")
        data["confidence"] = max(0.0, min(1.0, float(data["confidence"])))
        return data

    def rewrite(
        self, body_tex: str, job: Dict[str, str], analysis: Dict[str, Any]
    ) -> str:
        """Pass 2: rewrite the LaTeX body. Preserves all macros and structure."""
        system = r"""You are a professional resume writer who outputs LaTeX.

RULES:
- Output ONLY the rewritten LaTeX body content. No \documentclass, no \begin{document}, no \end{document}.
- Preserve every custom command and macro call from the original (e.g. \resumeSubheading, \resumeItem, \faEnvelope). Do NOT rename, redefine, or remove them.
- Preserve the sectioning structure (\section ordering, environment nesting).
- You may reorder items WITHIN a section, rephrase bullet text, and add missing keywords where factually truthful.
- Do NOT invent experience, metrics, or skills.
- Do NOT wrap output in markdown code fences."""

        gaps_block = json.dumps(analysis["gaps"], indent=2)
        user = f"""Rewrite this CV body for the target role.

EDITING PLAN:
- Narrative angle: {analysis.get('narrative_angle', 'N/A')}
- Missing keywords to weave in where truthful: {', '.join(analysis.get('missing_keywords', []))}
- Gaps:
{gaps_block}

TARGET ROLE: {job.get('title_raw', '')}
JOB DESCRIPTION (excerpt):
{job.get('description', '')[:3000]}

ORIGINAL CV BODY (LaTeX):
{body_tex}

Output the rewritten LaTeX body. Nothing else."""

        raw = self._complete(system, user, temperature=0.4, max_tokens=4096)
        # strip markdown fences if the model ignores the instruction
        return re.sub(r"^```(?:latex|tex)?\s*|\s*```$", "", raw.strip())

    def run(self, tex_source: str, job: Dict[str, str]) -> Dict[str, Any]:
        """Full pipeline: split → analyze → rewrite → reassemble."""
        preamble, body = self.split_latex(tex_source)
        analysis = self.analyze(body, job)
        rewritten_body = self.rewrite(body, job, analysis)

        # reassemble — preamble is byte-for-byte original
        full_tex = f"{preamble}\n{rewritten_body}\n\\end{{document}}"

        return {
            "analysis": analysis,
            "rewritten_tex": full_tex,
        }


with gr.Blocks(title="CV Rewrite Agent") as page:
    gr.Markdown("# AGENT")

page.launch(share=False, debug=True)
