"""
seed_data.py

Loads some sample data into the graph so the app has something to show:
candidates, skills, jobs, companies, certifications and the relationships
between them.

Run:
    python seed_data.py            # load data (safe to re-run, uses MERGE)
    python seed_data.py --reset    # wipes everything first, then loads

I based the sample data on entry-level IT hiring (QA/Automation, SDE, Data
Analyst, IT Support roles) since that's the space I'm actually applying in
and I wanted the demo to feel like something real, not made-up filler data.
"""

import argparse

from dotenv import load_dotenv
load_dotenv()

from db import get_driver, close_driver

SKILLS = [
    "Python", "Java", "JavaScript", "SQL", "Oracle SQL", "Manual Testing",
    "Playwright", "Selenium", "Pytest", "TestNG", "API Testing", "Postman",
    "Excel", "Power BI", "Power Query", "HTML", "CSS", "React",
    "Git", "Jira", "Agile", "Data Analysis", "Machine Learning",
    "Linux", "Networking Basics", "Customer Support", "SQL Server",
]

# skill -> [related skills]; stored both ways as an undirected RELATED_TO edge
SKILL_RELATIONS = [
    ("Selenium", "Playwright"),
    ("Playwright", "Pytest"),
    ("Manual Testing", "Playwright"),
    ("Manual Testing", "Selenium"),
    ("API Testing", "Postman"),
    ("API Testing", "Pytest"),
    ("SQL", "Oracle SQL"),
    ("SQL", "SQL Server"),
    ("SQL", "Data Analysis"),
    ("Excel", "Power BI"),
    ("Excel", "Power Query"),
    ("Power BI", "Data Analysis"),
    ("Data Analysis", "Machine Learning"),
    ("Data Analysis", "Python"),
    ("Python", "Machine Learning"),
    ("HTML", "CSS"),
    ("CSS", "React"),
    ("JavaScript", "React"),
    ("Java", "TestNG"),
    ("Git", "Agile"),
    ("Jira", "Agile"),
    ("Linux", "Networking Basics"),
    ("Customer Support", "Networking Basics"),
]

COMPANIES = [
    {"name": "Nova Systems", "industry": "IT Services"},
    {"name": "Brightpeak Software", "industry": "Product"},
    {"name": "Coastline Analytics", "industry": "Data & Analytics"},
    {"name": "Vertex Retail Tech", "industry": "E-commerce"},
    {"name": "Harborline Bank", "industry": "BFSI"},
    {"name": "Meridian Health Systems", "industry": "Healthcare IT"},
]

CANDIDATES = [
    {"id": "c1", "name": "Ananya Rao", "location": "Hyderabad", "experience_years": 0,
     "skills": [("Manual Testing", "intermediate"), ("Playwright", "intermediate"),
                ("Pytest", "intermediate"), ("Python", "beginner"), ("Git", "beginner"),
                ("Jira", "beginner")],
     "certs": ["PCEP"]},
    {"id": "c2", "name": "Rahul Menon", "location": "Bengaluru", "experience_years": 1,
     "skills": [("Java", "intermediate"), ("Selenium", "intermediate"), ("TestNG", "beginner"),
                ("API Testing", "beginner"), ("Git", "intermediate"), ("Agile", "beginner")],
     "certs": []},
    {"id": "c3", "name": "Sneha Iyer", "location": "Chennai", "experience_years": 0,
     "skills": [("Excel", "advanced"), ("Power BI", "intermediate"), ("SQL", "intermediate"),
                ("Data Analysis", "intermediate"), ("Power Query", "beginner")],
     "certs": []},
    {"id": "c4", "name": "Vikram Das", "location": "Pune", "experience_years": 2,
     "skills": [("Python", "advanced"), ("Machine Learning", "intermediate"),
                ("SQL", "intermediate"), ("Data Analysis", "advanced"), ("Git", "intermediate")],
     "certs": ["PCAP"]},
    {"id": "c5", "name": "Priya Nair", "location": "Visakhapatnam", "experience_years": 0,
     "skills": [("Python", "intermediate"), ("Oracle SQL", "intermediate"),
                ("Manual Testing", "beginner"), ("Playwright", "beginner"),
                ("Pytest", "beginner"), ("Git", "beginner")],
     "certs": ["PCEP", "PCAP"]},
    {"id": "c6", "name": "Arjun Kapoor", "location": "Hyderabad", "experience_years": 1,
     "skills": [("HTML", "advanced"), ("CSS", "advanced"), ("JavaScript", "intermediate"),
                ("React", "intermediate"), ("Git", "intermediate")],
     "certs": []},
    {"id": "c7", "name": "Divya Pillai", "location": "Kochi", "experience_years": 0,
     "skills": [("Customer Support", "intermediate"), ("Networking Basics", "beginner"),
                ("Linux", "beginner"), ("Excel", "intermediate")],
     "certs": []},
    {"id": "c8", "name": "Karthik Subramanian", "location": "Bengaluru", "experience_years": 3,
     "skills": [("Java", "advanced"), ("SQL", "advanced"), ("Agile", "intermediate"),
                ("Jira", "intermediate"), ("API Testing", "intermediate")],
     "certs": []},
]

JOBS = [
    {"id": "j1", "title": "QA Automation Engineer", "seniority": "Entry-level",
     "location": "Hyderabad", "company": "Nova Systems",
     "requires": ["Manual Testing", "Playwright", "Pytest", "Git"]},
    {"id": "j2", "title": "Manual Test Engineer", "seniority": "Entry-level",
     "location": "Chennai", "company": "Vertex Retail Tech",
     "requires": ["Manual Testing", "Jira", "SQL"]},
    {"id": "j3", "title": "SDET", "seniority": "Associate",
     "location": "Bengaluru", "company": "Brightpeak Software",
     "requires": ["Java", "Selenium", "TestNG", "API Testing", "Git"]},
    {"id": "j4", "title": "Data Analyst", "seniority": "Entry-level",
     "location": "Chennai", "company": "Coastline Analytics",
     "requires": ["Excel", "SQL", "Power BI", "Data Analysis"]},
    {"id": "j5", "title": "Junior Data Scientist", "seniority": "Associate",
     "location": "Pune", "company": "Coastline Analytics",
     "requires": ["Python", "Machine Learning", "SQL", "Data Analysis"]},
    {"id": "j6", "title": "Frontend Developer", "seniority": "Entry-level",
     "location": "Hyderabad", "company": "Brightpeak Software",
     "requires": ["HTML", "CSS", "JavaScript", "React", "Git"]},
    {"id": "j7", "title": "IT Support Specialist", "seniority": "Entry-level",
     "location": "Kochi", "company": "Harborline Bank",
     "requires": ["Customer Support", "Networking Basics", "Linux"]},
    {"id": "j8", "title": "QA Automation Engineer II", "seniority": "Associate",
     "location": "Bengaluru", "company": "Meridian Health Systems",
     "requires": ["Manual Testing", "Selenium", "API Testing", "Agile"]},
    {"id": "j9", "title": "Database & Reporting Analyst", "seniority": "Entry-level",
     "location": "Visakhapatnam", "company": "Harborline Bank",
     "requires": ["Oracle SQL", "Excel", "Power BI"]},
    {"id": "j10", "title": "Backend Engineer (Java)", "seniority": "Associate",
     "location": "Bengaluru", "company": "Vertex Retail Tech",
     "requires": ["Java", "SQL", "Agile", "Jira"]},
]

# candidate_id -> [(job_id, status)]
APPLICATIONS = [
    ("c1", "j1", "under_review"), ("c1", "j8", "applied"), ("c1", "j2", "applied"),
    ("c2", "j3", "interview"), ("c2", "j8", "applied"), ("c2", "j10", "applied"),
    ("c3", "j4", "under_review"), ("c3", "j9", "applied"),
    ("c4", "j5", "interview"), ("c4", "j4", "applied"),
    ("c5", "j1", "applied"), ("c5", "j9", "applied"), ("c5", "j2", "applied"),
    ("c6", "j6", "under_review"),
    ("c7", "j7", "applied"),
    ("c8", "j10", "interview"), ("c8", "j3", "applied"),
]


def clear_graph(session):
    session.run("MATCH (n) DETACH DELETE n")
    print("Cleared existing graph data.")


def load_skills(session):
    session.run(
        "UNWIND $rows AS name MERGE (:Skill {name: name})",
        rows=SKILLS,
    )
    session.run(
        """
        UNWIND $rows AS row
        MATCH (a:Skill {name: row.a}), (b:Skill {name: row.b})
        MERGE (a)-[:RELATED_TO]-(b)
        """,
        rows=[{"a": a, "b": b} for a, b in SKILL_RELATIONS],
    )
    print(f"Loaded {len(SKILLS)} skills and {len(SKILL_RELATIONS)} skill relations.")


def load_companies(session):
    session.run(
        "UNWIND $rows AS row MERGE (c:Company {name: row.name}) SET c.industry = row.industry",
        rows=COMPANIES,
    )
    print(f"Loaded {len(COMPANIES)} companies.")


def load_candidates(session):
    session.run(
        """
        UNWIND $rows AS row
        MERGE (c:Candidate {id: row.id})
        SET c.name = row.name, c.location = row.location,
            c.experience_years = row.experience_years
        """,
        rows=CANDIDATES,
    )
    skill_rows = [
        {"candidate_id": cand["id"], "skill": name, "proficiency": prof}
        for cand in CANDIDATES for name, prof in cand["skills"]
    ]
    session.run(
        """
        UNWIND $rows AS row
        MATCH (c:Candidate {id: row.candidate_id}), (s:Skill {name: row.skill})
        MERGE (c)-[hs:HAS_SKILL]->(s)
        SET hs.proficiency = row.proficiency
        """,
        rows=skill_rows,
    )
    cert_rows = [
        {"candidate_id": cand["id"], "cert": cert}
        for cand in CANDIDATES for cert in cand["certs"]
    ]
    session.run(
        """
        UNWIND $rows AS row
        MERGE (cert:Certification {name: row.cert})
        WITH row, cert
        MATCH (c:Candidate {id: row.candidate_id})
        MERGE (c)-[:HOLDS_CERT]->(cert)
        """,
        rows=cert_rows,
    )
    print(f"Loaded {len(CANDIDATES)} candidates with skills and certifications.")


def load_jobs(session):
    session.run(
        """
        UNWIND $rows AS row
        MERGE (j:Job {id: row.id})
        SET j.title = row.title, j.seniority = row.seniority, j.location = row.location
        WITH row, j
        MATCH (co:Company {name: row.company})
        MERGE (j)-[:POSTED_BY]->(co)
        """,
        rows=JOBS,
    )
    req_rows = [
        {"job_id": job["id"], "skill": skill}
        for job in JOBS for skill in job["requires"]
    ]
    session.run(
        """
        UNWIND $rows AS row
        MATCH (j:Job {id: row.job_id}), (s:Skill {name: row.skill})
        MERGE (j)-[:REQUIRES_SKILL]->(s)
        """,
        rows=req_rows,
    )
    print(f"Loaded {len(JOBS)} jobs with required skills.")


def load_applications(session):
    rows = [
        {"candidate_id": cid, "job_id": jid, "status": status}
        for cid, jid, status in APPLICATIONS
    ]
    session.run(
        """
        UNWIND $rows AS row
        MATCH (c:Candidate {id: row.candidate_id}), (j:Job {id: row.job_id})
        MERGE (c)-[a:APPLIED_TO]->(j)
        SET a.status = row.status
        """,
        rows=rows,
    )
    print(f"Loaded {len(APPLICATIONS)} applications.")


def main():
    parser = argparse.ArgumentParser(description="Seed the SkillGraph database.")
    parser.add_argument("--reset", action="store_true", help="wipe the graph before loading")
    args = parser.parse_args()

    driver = get_driver()
    with driver.session() as session:
        if args.reset:
            clear_graph(session)
        load_skills(session)
        load_companies(session)
        load_candidates(session)
        load_jobs(session)
        load_applications(session)

    close_driver()
    print("Done.")


if __name__ == "__main__":
    main()
