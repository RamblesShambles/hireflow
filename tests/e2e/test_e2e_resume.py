"""E2E: Resume upload and download workflow."""

import io
import uuid

import pytest
from tests.e2e.conftest import api_create_candidate


class TestResumeFlow:
    """Upload and download resumes for candidates."""

    def test_upload_and_download_resume(self, client, tmp_path):
        """Upload a PDF resume, then download it and verify contents."""
        candidate = api_create_candidate(client, name="Resume Test", email="resume@test.com")
        cand_id = candidate["id"]

        # Create a fake PDF file (minimal valid PDF header)
        pdf_content = b"%PDF-1.4 fake resume content for testing"

        # Upload
        upload_resp = client.post(
            f"/api/candidates/{cand_id}/resume",
            files={"file": ("resume.pdf", io.BytesIO(pdf_content), "application/pdf")},
        )
        assert upload_resp.status_code == 201
        resume_data = upload_resp.json()
        assert resume_data["filename"] == "resume.pdf"
        assert resume_data["mime_type"] == "application/pdf"
        assert resume_data["file_size"] == len(pdf_content)
        assert resume_data["candidate_id"] == cand_id

        # Download
        download_resp = client.get(f"/api/candidates/{cand_id}/resume")
        assert download_resp.status_code == 200
        assert download_resp.content == pdf_content

    def test_upload_invalid_file_type(self, client):
        """Uploading a non-PDF/DOC file returns 400."""
        candidate = api_create_candidate(client, name="Bad Upload", email="badupload@test.com")
        cand_id = candidate["id"]

        resp = client.post(
            f"/api/candidates/{cand_id}/resume",
            files={"file": ("image.png", io.BytesIO(b"fake png"), "image/png")},
        )
        assert resp.status_code == 400

    def test_download_resume_no_resume(self, client):
        """Downloading resume for a candidate with no resume returns 404."""
        candidate = api_create_candidate(client, name="No Resume", email="noresume@test.com")
        resp = client.get(f"/api/candidates/{candidate['id']}/resume")
        assert resp.status_code == 404

    def test_resume_appears_on_candidate_detail(self, client):
        """After uploading, the resume appears in the candidate detail response."""
        candidate = api_create_candidate(client, name="Detail Resume", email="detailres@test.com")
        cand_id = candidate["id"]

        pdf_content = b"%PDF-1.4 test resume"
        client.post(
            f"/api/candidates/{cand_id}/resume",
            files={"file": ("cv.pdf", io.BytesIO(pdf_content), "application/pdf")},
        )

        detail = client.get(f"/api/candidates/{cand_id}")
        assert detail.status_code == 200
        cand = detail.json()
        assert len(cand.get("resumes", [])) >= 1
        assert cand["resumes"][0]["filename"] == "cv.pdf"
