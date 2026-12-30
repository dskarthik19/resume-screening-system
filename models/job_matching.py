"""TF-IDF + Cosine Similarity job matching and Scikit-learn ML job role classifier."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline

from config import Config
from modules.sample_data import SAMPLE_JOBS

logger = logging.getLogger(__name__)

_DEGREE_RANK = {
    "none": 0,
    "diploma": 1,
    "associate": 1,
    "bachelor": 2,
    "b.tech": 2,
    "b.e": 2,
    "b.s": 2,
    "b.sc": 2,
    "bca": 2,
    "b.com": 2,
    "master": 3,
    "m.tech": 3,
    "m.e": 3,
    "m.s": 3,
    "m.sc": 3,
    "mca": 3,
    "mba": 3,
    "phd": 4,
    "doctor": 4,
}


def _education_level_rank(text: str) -> int:
    lower = (text or "").lower()
    best = 0
    for token, rank in _DEGREE_RANK.items():
        if token in lower:
            best = max(best, rank)
    return best


def _build_job_corpus_text(job: dict) -> str:
    req = " ".join(job.get("required_skills", []))
    pref = " ".join(job.get("preferred_skills", []))
    parts = [
        job.get("role_name", ""),
        job.get("description", ""),
        job.get("responsibilities", ""),
        req,
        req,  # emphasize required technical terms
        pref,
        job.get("keywords_text", ""),
    ]
    return " ".join(p for p in parts if p).lower()


def _build_resume_corpus_text(resume_cleaned_text: str, skill_names: list[str], projects: list[dict], certs: list[dict]) -> str:
    skills_str = " ".join(skill_names)
    proj_str = " ".join(
        f"{p.get('title', '')} {' '.join(p.get('technologies', []))} {p.get('description', '')}"
        for p in projects
    )
    cert_str = " ".join(f"{c.get('certification_name', '')} {c.get('issuer', '')}" for c in certs)
    return " ".join([resume_cleaned_text, skills_str, skills_str, proj_str, cert_str]).lower()


class JobMatcher:
    """Computes TF-IDF Cosine Similarity and multi-factor compatibility scores."""

    def __init__(self) -> None:
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            min_df=1,
            token_pattern=r"(?u)\b[a-zA-Z0-9][a-zA-Z0-9+#./-]*\b",
        )

    def match_resume_to_jobs(
        self,
        *,
        resume_cleaned_text: str,
        candidate_skills: list[dict],
        education_entries: list[dict],
        experience_years: float,
        certifications: list[dict],
        projects: list[dict],
        jobs: list[dict],
    ) -> list[dict]:
        """Score a candidate resume dynamically against all provided job descriptions."""
        if not jobs:
            return []

        skill_names = [s["skill_name"] for s in candidate_skills]
        skill_lower_map = {s["skill_name"].lower(): s for s in candidate_skills}

        resume_doc = _build_resume_corpus_text(resume_cleaned_text, skill_names, projects, certifications)
        job_docs = [_build_job_corpus_text(job) for job in jobs]

        tfidf_matrix = self.vectorizer.fit_transform([resume_doc, *job_docs])
        feature_names = np.array(self.vectorizer.get_feature_names_out())
        resume_vec = tfidf_matrix[0]
        resume_arr = resume_vec.toarray().ravel()

        candidate_edu_rank = max(
            (_education_level_rank(e.get("degree", "")) for e in education_entries),
            default=0,
        )

        results: list[dict] = []
        for idx, job in enumerate(jobs):
            job_vec = tfidf_matrix[idx + 1]
            # Vectors are L2-normalized by TfidfVectorizer, so dot product == cosine similarity.
            raw_cosine = float((resume_vec @ job_vec.T).toarray().ravel()[0])
            raw_cosine = max(0.0, min(1.0, raw_cosine))
            # Scale cosine similarity smoothly into a readable 0-100 compatibility component.
            tfidf_score = round(min(100.0, raw_cosine * 215.0), 1)

            # Extract top shared TF-IDF keywords explaining similarity
            job_arr = job_vec.toarray().ravel()
            shared_weights = resume_arr * job_arr
            top_indices = np.argsort(shared_weights)[::-1]
            matched_keywords = [
                str(feature_names[i])
                for i in top_indices[:15]
                if shared_weights[i] > 0.0
            ][:10]

            # Required & preferred skill comparison
            req_skills = list(job.get("required_skills", []))
            pref_skills = list(job.get("preferred_skills", []))

            matched_req = [s for s in req_skills if s.lower() in skill_lower_map]
            missing_req = [s for s in req_skills if s.lower() not in skill_lower_map]
            matched_pref = [s for s in pref_skills if s.lower() in skill_lower_map]

            req_ratio = len(matched_req) / len(req_skills) if req_skills else 0.0
            pref_ratio = len(matched_pref) / len(pref_skills) if pref_skills else 0.0
            skill_score = round(min(100.0, (req_ratio * 78.0 + pref_ratio * 22.0)), 1)

            # Education alignment
            min_edu_rank = _education_level_rank(job.get("min_education", ""))
            if candidate_edu_rank == 0:
                edu_score = 45.0
            elif candidate_edu_rank >= min_edu_rank:
                edu_score = 100.0
            elif candidate_edu_rank == min_edu_rank - 1:
                edu_score = 72.0
            else:
                edu_score = 50.0

            # Experience alignment
            min_exp = float(job.get("min_experience_years", 0.0) or 0.0)
            if min_exp <= 0:
                exp_score = 100.0
            elif experience_years >= min_exp:
                exp_score = 100.0
            elif experience_years >= min_exp * 0.6:
                exp_score = 78.0
            elif experience_years > 0:
                exp_score = 58.0
            else:
                exp_score = 38.0

            # Project & certification relevance
            all_job_skills_lower = {s.lower() for s in req_skills + pref_skills}
            proj_hits = 0
            for proj in projects:
                proj_blob = f"{proj.get('title', '')} {' '.join(proj.get('technologies', []))} {proj.get('description', '')}".lower()
                if any(sk in proj_blob for sk in all_job_skills_lower):
                    proj_hits += 1
            project_score = round(min(100.0, 25.0 + proj_hits * 35.0) if projects else 20.0, 1)

            cert_hits = 0
            role_tokens = [tok for tok in re.findall(r"[a-z0-9]+", job["role_name"].lower()) if len(tok) > 2]
            for cert in certifications:
                cert_blob = f"{cert.get('certification_name', '')} {cert.get('issuer', '')}".lower()
                if any(sk in cert_blob for sk in all_job_skills_lower) or any(rt in cert_blob for rt in role_tokens):
                    cert_hits += 1
            cert_score = round(min(100.0, 30.0 + cert_hits * 35.0) if certifications else 25.0, 1)

            overall = round(
                min(
                    100.0,
                    0.42 * skill_score
                    + 0.28 * tfidf_score
                    + 0.10 * edu_score
                    + 0.10 * exp_score
                    + 0.05 * project_score
                    + 0.05 * cert_score,
                ),
                1,
            )

            eligibility_status = _determine_eligibility(overall, req_ratio, experience_years, min_exp)
            explanation = _build_explanation(
                role_name=job["role_name"],
                overall=overall,
                raw_cosine=raw_cosine,
                matched_req=matched_req,
                matched_pref=matched_pref,
                missing_req=missing_req,
                matched_keywords=matched_keywords,
                eligibility_status=eligibility_status,
            )

            results.append(
                {
                    "job_role_id": job["id"],
                    "role_name": job["role_name"],
                    "overall_score": overall,
                    "tfidf_cosine_score": tfidf_score,
                    "raw_cosine_similarity": round(raw_cosine, 4),
                    "skill_match_score": skill_score,
                    "education_score": round(edu_score, 1),
                    "experience_score": round(exp_score, 1),
                    "certification_score": cert_score,
                    "project_score": project_score,
                    "eligibility_status": eligibility_status,
                    "matched_skills": matched_req + matched_pref,
                    "missing_skills": missing_req,
                    "matched_keywords": matched_keywords,
                    "explanation": explanation,
                }
            )

        results.sort(key=lambda r: (-r["overall_score"], -r["skill_match_score"], -r["raw_cosine_similarity"]))
        for rank, item in enumerate(results, start=1):
            item["rank_order"] = rank
        return results


def _determine_eligibility(overall: float, req_ratio: float, exp_years: float, min_exp: float) -> str:
    if overall >= 72 and req_ratio >= 0.60 and exp_years >= max(0.0, min_exp - 0.5):
        return "Strong Fit"
    if overall >= 55 and req_ratio >= 0.45:
        return "Eligible"
    if overall >= 40:
        return "Partially Eligible"
    return "Upskill Recommended"


def _build_explanation(
    *,
    role_name: str,
    overall: float,
    raw_cosine: float,
    matched_req: list[str],
    matched_pref: list[str],
    missing_req: list[str],
    matched_keywords: list[str],
    eligibility_status: str,
) -> str:
    parts = [f"{overall:.1f}% compatibility with {role_name} ({eligibility_status}; TF-IDF cosine: {raw_cosine:.3f})."]
    if matched_req:
        parts.append(f"Matched required skills: {', '.join(matched_req[:6])}.")
    if matched_pref:
        parts.append(f"Bonus preferred skills: {', '.join(matched_pref[:4])}.")
    if matched_keywords:
        parts.append(f"Key shared terms: {', '.join(matched_keywords[:6])}.")
    if missing_req:
        parts.append(f"Primary gaps to close: {', '.join(missing_req[:4])}.")
    return " ".join(parts)


class JobRoleClassifier:
    """Supervised ML classifier (TF-IDF + Logistic Regression) predicting best-fit job role."""

    def __init__(self, model_path: str | Path | None = None) -> None:
        self.model_path = Path(model_path or Config.CLASSIFIER_PATH)
        self.pipeline: Pipeline | None = None
        self.cv_accuracy: float = 0.0
        self._load_or_train()

    @staticmethod
    def _build_training_corpus() -> tuple[list[str], list[str]]:
        """Generate deterministic multi-perspective labeled training samples per role."""
        templates = [
            "Experienced {role} proficient in {req_all}. Key focus: {desc}.",
            "Software professional specializing in {req_a} and {pref_a}. Delivered solutions involving {keywords}.",
            "Hands-on {role} projects built with {req_b} and {pref_b}. Responsibilities: {resp}.",
            "Technical stack includes {req_all}, {pref_a}. Strong foundation in {keywords}.",
            "Seeking {role} opportunity applying {req_a}, {req_b}, and {pref_b} in production environments.",
            "Academic and industry projects using {pref_all} alongside core skills {req_a}. {desc}.",
            "Developed scalable systems with {req_b} and {pref_a}. Experience with {resp}.",
            "Built portfolio work covering {keywords} using {req_a}, {pref_a}, and {pref_b}.",
            "Certified specialist skilled in {req_all}. Focus areas: {keywords}.",
            "Entry level {role} trained in {req_a} and {req_b} with coursework and labs in {pref_b}.",
        ]
        texts: list[str] = []
        labels: list[str] = []

        for job in SAMPLE_JOBS:
            role = job["role_name"]
            req = job["required_skills"]
            pref = job["preferred_skills"]
            half_r = max(1, len(req) // 2)
            half_p = max(1, len(pref) // 2)
            values = {
                "role": role,
                "req_all": " ".join(req),
                "req_a": " ".join(req[: half_r + 1]),
                "req_b": " ".join(req[half_r - 1 :]),
                "pref_all": " ".join(pref),
                "pref_a": " ".join(pref[: half_p + 1]),
                "pref_b": " ".join(pref[half_p - 1 :]),
                "desc": job["description"],
                "resp": job["responsibilities"],
                "keywords": job["keywords_text"],
            }
            for tmpl in templates:
                texts.append(tmpl.format(**values).lower())
                labels.append(role)

        return texts, labels

    def train_and_save(self) -> float:
        texts, labels = self._build_training_corpus()
        pipeline = Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 2),
                        sublinear_tf=True,
                        min_df=1,
                        token_pattern=r"(?u)\b[a-zA-Z0-9][a-zA-Z0-9+#./-]*\b",
                    ),
                ),
                ("clf", LogisticRegression(max_iter=1000, C=3.0)),
            ]
        )

        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        scores = cross_val_score(pipeline, texts, labels, cv=cv, scoring="accuracy")
        cv_acc = float(scores.mean())

        pipeline.fit(texts, labels)
        self.pipeline = pipeline
        self.cv_accuracy = round(cv_acc * 100.0, 1)

        try:
            self.model_path.parent.mkdir(parents=True, exist_ok=True)
            joblib.dump({"pipeline": pipeline, "cv_accuracy": self.cv_accuracy}, self.model_path)
        except Exception as exc:
            logger.warning("Could not cache role classifier artifact: %s", exc)
        return self.cv_accuracy

    def _load_or_train(self) -> None:
        if self.model_path.is_file():
            try:
                bundle = joblib.load(self.model_path)
                self.pipeline = bundle["pipeline"]
                self.cv_accuracy = float(bundle.get("cv_accuracy", 0.0))
                return
            except Exception as exc:
                logger.warning("Failed to load cached classifier, retraining: %s", exc)
        self.train_and_save()

    def predict(self, cleaned_text: str, skill_names: list[str], top_k: int = 3) -> dict:
        """Predict most likely job role and top-k class probabilities."""
        if self.pipeline is None:
            self.train_and_save()
        assert self.pipeline is not None

        doc = f"{cleaned_text} {' '.join(skill_names)} {' '.join(skill_names)}".strip().lower()
        if not doc:
            return {"predicted_role": "General Software Developer", "confidence": 0.0, "top_predictions": [], "cv_accuracy": self.cv_accuracy}

        probs = self.pipeline.predict_proba([doc])[0]
        classes = self.pipeline.classes_
        ranked_idx = np.argsort(probs)[::-1][:top_k]

        top_preds = [
            {"role": str(classes[i]), "confidence": round(float(probs[i]) * 100.0, 1)}
            for i in ranked_idx
        ]
        return {
            "predicted_role": top_preds[0]["role"],
            "confidence": top_preds[0]["confidence"],
            "top_predictions": top_preds,
            "cv_accuracy": self.cv_accuracy,
        }
