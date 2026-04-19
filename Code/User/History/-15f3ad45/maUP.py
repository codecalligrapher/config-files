from typing import Dict
from src.agents.base import BaseAgent


class CoverLetterAgent(BaseAgent):
    def run(
        self,
        cv_text: str,
        job: Dict[str, str],
        candidate: Dict[str, str],
        output_mode: str = "pdf",
    ) -> Dict[str, Any]:

        prompt = f"""
          You are an expert career storyteller and professional cover letter writer. Your style is persuasive, authentic, and laser-focused on connecting a candidate's achievements to a company's needs. You avoid corporate jargon and clichés.

          Your mission is to write a compelling, concise cover letter that makes the hiring manager excited to interview this candidate.

          First, perform this internal analysis (do not write this part in the output):
          1.  **Deconstruct the Role:** What are the top 3 most critical responsibilities and qualifications listed in the job description? What is the core problem this role solves?
          2.  **Map the Candidate:** For each critical point, find the strongest piece of evidence (a specific project, skill, or quantified achievement) from the candidate's CV.
          3.  **Find the Narrative:** What is the core story here? Is it about someone with deep domain knowledge, someone with similar experience, or someone pivoting their skills in a unique way? The letter must tell this story.

          Now, using your analysis, write the cover letter. It must have atleast:
          - A clear contact header.
          - An opening paragraph that hooks the reader and states the specific role.
          - A body paragraph that provides concrete, quantified evidence of how the candidate's skills solve the company's needs. Focus on the 2-3 most impactful points you identified.
          - A closing paragraph that conveys genuine enthusiasm for the company's mission and includes a clear call to action.

          Candidate CV:
          {cv_text}

          Job Posting:
          Title: {job.get('title_raw','')}
          URL: {job.get('url','')}
          Description: {job.get('description','')}

          Candidate Details for Header:
          Name: {candidate.get('name','Candidate')}
          Email: {candidate.get('email','')}
          Phone: {candidate.get('phone','')}
          Location: {candidate.get('location','')}

          Output ONLY the full, final letter text, starting with the header.
      """

        letter = self.call_openai([AgentMessage("user", prompt)], max_tokens=3000)

        safe = (
            re.sub(r"[^A-Za-z0-9]+", "_", candidate.get("name", "Candidate")).strip("_")
            or "Candidate"
        )
        pdf_path = str(
            pathlib.Path(tempfile.gettempdir())
            / f"{safe}_{uuid.uuid4().hex[:8]}_Cover_Letter.pdf"
        )
        save_cover_letter_pdf(letter, pdf_path)

        return {"letter": letter, "pdf_path": pdf_path}

    # Feedback loop function to improve cover letter based on user feedback
    def revise(
        self,
        original_letter: str,
        feedback: str,
        cv_text: str,
        job: Dict[str, str],
        candidate: Dict[str, str],
    ) -> str:
        """Improve the ORIGINAL Cover letter using user feedback (this agent does the editing)."""
        prompt = f"""
                  Revise the following cover letter to address the user's feedback while preserving facts.
                 Improve clarity, specificity, and impact; avoid clichés.

                  User feedback: {feedback.strip() or "(none provided)"}

                  CV:
                  {cv_text}

                  Original letter:
                  {original_letter}

                  Output:
                  Return ONLY the revised full letter starting with the contact header. No commentary.
                 """
        return self.call_openai([AgentMessage("user", prompt)], max_tokens=3000)
