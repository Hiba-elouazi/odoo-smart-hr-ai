from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import os

from ...ai.cv_parser import parse_cv
from ...ai.matcher import compute_match_score

class HrApplicant(models.Model):
    _inherit = "hr.applicant"

    extracted_skills = fields.Text("Extracted Skills", readonly=True)
    matching_score = fields.Float("Matching Score", readonly=True)
    matched_level = fields.Selection(
        [
            ("high", "High"),
            ("medium", "Medium"),
            ("low", "Low")
        ],
        string="Priority",
        readonly=True
    )

    @api.onchange("cv")  # adjust field name if your attachment field is different
    def _onchange_cv(self):
        if not self.cv:
            return

        # Save PDF temporarily
        pdf_data = base64.b64decode(self.cv)
        temp_path = "/tmp/odoo_cv.pdf"
        with open(temp_path, "wb") as f:
            f.write(pdf_data)

        try:
            result = parse_cv(temp_path)
        except Exception:
            raise UserError("CV unreadable or invalid PDF.")

        # Extract skills
        skills = result.get("skills", [])
        self.extracted_skills = ", ".join(skills)

        # Compute score if the applicant is linked to a job
        job = self.job_id
        if job:
            job_skills = getattr(job, "job_skills", [])  # optional field
            score = compute_match_score(skills, job.description or "", job_skills)
            self.matching_score = score

            if score >= 70:
                self.matched_level = "high"
            elif score >= 40:
                self.matched_level = "medium"
            else:
                self.matched_level = "low"
