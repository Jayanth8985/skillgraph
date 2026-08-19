"""
queries.py

All the Cypher for the app, kept in one file so it's easy to find and
explain. Everything here is run with parameters through the driver, no
string formatting into the query itself.
"""

LIST_CANDIDATES = """
MATCH (c:Candidate)
RETURN c.id AS id, c.name AS name, c.location AS location,
       c.experience_years AS experience_years
ORDER BY c.name
"""

LIST_JOBS = """
MATCH (j:Job)-[:POSTED_BY]->(co:Company)
RETURN j.id AS id, j.title AS title, j.seniority AS seniority,
       j.location AS location, co.name AS company
ORDER BY j.title
"""

CANDIDATE_PROFILE = """
MATCH (c:Candidate {id: $candidate_id})
OPTIONAL MATCH (c)-[hs:HAS_SKILL]->(s:Skill)
OPTIONAL MATCH (c)-[:HOLDS_CERT]->(cert:Certification)
RETURN c.id AS id, c.name AS name, c.location AS location,
       c.experience_years AS experience_years,
       collect(DISTINCT {name: s.name, proficiency: hs.proficiency}) AS skills,
       collect(DISTINCT cert.name) AS certifications
"""

# Job matching: go from the candidate to their skills, one more hop out to
# skills that are related (e.g. Selenium -> Playwright), then find jobs that
# need any of those skills, and rank by how much of the job's requirement
# list is covered. This is a 2-3 hop traversal - doing this in SQL would
# mean a few self-joins on a skills-bridge table and it gets messier every
# time you want to widen the "related skill" search.
RECOMMEND_JOBS_FOR_CANDIDATE = """
MATCH (c:Candidate {id: $candidate_id})-[:HAS_SKILL]->(s:Skill)
OPTIONAL MATCH (s)-[:RELATED_TO]-(adjacent:Skill)
WITH c, collect(DISTINCT s) + collect(DISTINCT adjacent) AS reachableSkills
UNWIND reachableSkills AS skill
MATCH (j:Job)-[:REQUIRES_SKILL]->(skill)
MATCH (j)-[:POSTED_BY]->(co:Company)
MATCH (j)-[:REQUIRES_SKILL]->(allReq:Skill)
WITH j, co, count(DISTINCT skill) AS matched, count(DISTINCT allReq) AS total
RETURN j.id AS job_id, j.title AS title, co.name AS company,
       j.seniority AS seniority, j.location AS location,
       matched, total,
       round(100.0 * matched / total) AS match_percent
ORDER BY match_percent DESC, matched DESC
LIMIT $limit
"""

# "People who applied where you applied, also applied here" - this is a
# classic graph pattern. In a relational table this would be a self-join
# of applications against applications, filtered to exclude jobs the
# candidate already applied to, then grouped and counted.
PEER_RECOMMENDATIONS = """
MATCH (c:Candidate {id: $candidate_id})-[:APPLIED_TO]->(shared:Job)<-[:APPLIED_TO]-(peer:Candidate)
WHERE peer.id <> c.id
MATCH (peer)-[:APPLIED_TO]->(other:Job)
WHERE NOT (c)-[:APPLIED_TO]->(other)
MATCH (other)-[:POSTED_BY]->(co:Company)
WITH other, co, count(DISTINCT peer) AS peer_count
RETURN other.id AS job_id, other.title AS title, co.name AS company,
       peer_count
ORDER BY peer_count DESC
LIMIT $limit
"""

# For one job: which required skills does the candidate already have, and
# for the ones they're missing, is there a short chain of related skills
# connecting something they know to what's required? shortestPath() with a
# variable hop count (1 to 3) is the kind of thing that needs a recursive
# CTE in SQL and even then doesn't hand you back the actual path easily.
SKILL_GAP_FOR_JOB = """
MATCH (j:Job {id: $job_id})-[:REQUIRES_SKILL]->(req:Skill)
OPTIONAL MATCH (c:Candidate {id: $candidate_id})-[:HAS_SKILL]->(req)
WITH j, req, c IS NOT NULL AS has_skill
OPTIONAL MATCH bridge = shortestPath(
    (cand:Candidate {id: $candidate_id})-[:HAS_SKILL]->(:Skill)-[:RELATED_TO*1..3]-(req)
) WHERE NOT has_skill
RETURN req.name AS skill, has_skill,
       CASE WHEN bridge IS NULL THEN NULL
            ELSE [n IN nodes(bridge) WHERE n:Skill | n.name] END AS bridge_path
ORDER BY has_skill ASC, skill
"""

# small neighborhood around one candidate, used to draw the graph picture
# on the dashboard (candidate -> skills -> jobs -> companies)
CANDIDATE_NEIGHBORHOOD = """
MATCH (c:Candidate {id: $candidate_id})
OPTIONAL MATCH (c)-[:HAS_SKILL]->(s:Skill)
OPTIONAL MATCH (s)-[:RELATED_TO]-(rs:Skill)
OPTIONAL MATCH (j:Job)-[:REQUIRES_SKILL]->(s)
OPTIONAL MATCH (j)-[:POSTED_BY]->(co:Company)
WITH c,
     collect(DISTINCT s) AS skills,
     collect(DISTINCT rs) AS related_skills,
     collect(DISTINCT j) AS jobs,
     collect(DISTINCT co) AS companies
RETURN c, skills, related_skills, jobs, companies
"""

SEARCH_JOBS_BY_SKILL_NAME = """
MATCH (j:Job)-[:REQUIRES_SKILL]->(s:Skill)
WHERE toLower(s.name) CONTAINS toLower($term)
MATCH (j)-[:POSTED_BY]->(co:Company)
RETURN DISTINCT j.id AS id, j.title AS title, co.name AS company,
       j.location AS location
ORDER BY j.title
LIMIT 25
"""
