from app.schemas import JobAnalysis, JobAnalyzeRequest

SKILLS = (
    "Python", "Java", "JavaScript", "TypeScript", "React", "SQL", "AWS", "GCP",
    "Kubernetes", "Docker", "Algorithms", "Data structures", "System design",
    "Distributed systems", "Machine learning", "FastAPI", "Node.js",
)


def analyze_job(request: JobAnalyzeRequest) -> JobAnalysis:
    """Deterministic baseline used when no external LLM provider is configured.

    The return shape is deliberately the same one the CrewAI job-analysis agent will emit.
    """
    description = request.job_description.lower()
    skills = [skill for skill in SKILLS if skill.lower() in description]
    responsibilities = [line.strip(" -•\t") for line in request.job_description.splitlines()
                        if any(term in line.lower() for term in ("build", "design", "lead", "develop", "own"))]
    seniority = "senior" if any(term in description for term in ("senior", "staff", "lead", "7+ years")) else "mid"
    return JobAnalysis(
        company=request.company, role=request.role, interview_date=request.interview_date,
        extracted_skills=skills or ["Algorithms", "Data structures", "System design"],
        seniority=seniority, responsibilities=responsibilities[:5],
    )
