# SkillGraph

This is my submission for the Wexa AI CognoDB take-home. It's a small app
that matches candidates to jobs based on skills, using a graph database
(CognoDB / Neo4j-compatible) instead of a normal relational one.

**Live demo:** https://skillgraph-production-5aba.up.railway.app/
**Screen recording:** [Screenshots/video.mp4](Screenshots/video.mp4)

## What it does / why I picked this

I model entry-level IT hiring — candidates, their skills, jobs, the skills
those jobs need, companies, and who applied where. I picked this instead of
something more generic because it's basically what I'm doing right now
(job hunting), so I actually had opinions about what data and questions
would be useful, instead of guessing at a use case I don't care about.

The app answers three things:

1. **Which jobs fit me** — based on skills I have, plus skills that are
   "adjacent" to mine (e.g. if I know Selenium, that's close to a job that
   wants Playwright).
2. **What are people like me applying to** — other candidates who applied
   to the same jobs I did, and what else they applied to that I haven't.
3. **For one job, what am I missing** — and whether there's a short chain
   of related skills connecting something I already know to what's
   required.

## Why a graph database for this

Honestly the data itself (candidates, skills, jobs) isn't that different
from a normal SQL table setup. What's different is the *questions* I'm
asking, which are all about following connections, not filtering rows:

- The job-matching query is a 3-hop walk: candidate → skill → related
  skill → job that needs it. In Postgres that's a few self-joins on a
  skills-bridge table, and it gets worse every time you add another hop of
  "related skill."
- "People who applied where I applied, also applied to X" is the same kind
  of self-join pattern, just on the applications table instead. This is
  the textbook graph use case (friend-of-a-friend style query) and it's
  one `MATCH` pattern in Cypher instead of a couple of joins + a group by.
- The skill-gap "bridge" query uses `shortestPath()` with a variable
  number of hops (1 to 3). SQL can technically do this with a recursive
  CTE but it's a lot more code, and pulling the actual path back out
  (not just "yes it's reachable") is annoying.

None of these are complicated ideas on their own, they're just
connection-shaped, which is exactly what a graph db is built for.

## Data model

```mermaid
graph LR
    Candidate -->|HAS_SKILL proficiency| Skill
    Candidate -->|HOLDS_CERT| Certification
    Candidate -->|APPLIED_TO status| Job
    Job -->|REQUIRES_SKILL| Skill
    Job -->|POSTED_BY| Company
    Skill -->|RELATED_TO| Skill
```

Nodes: `Candidate`, `Skill`, `Job`, `Company`, `Certification`
Relationships: `HAS_SKILL`, `HOLDS_CERT`, `REQUIRES_SKILL`, `POSTED_BY`,
`APPLIED_TO`, `RELATED_TO` (skill-to-skill, undirected)

## Files

```
app.py            - flask routes / api
db.py             - connects to CognoDB, handles errors
queries.py        - all the cypher queries, one place
seed_data.py      - loads sample candidates/jobs/skills/companies
templates/, static/ - the frontend
```

## Running it

1. Sign up at console.cognodb.com, make a free instance, grab the URI +
   password.
2. `cp .env.example .env` and fill in `NEO4J_URI` / `NEO4J_PASSWORD`.
3. `pip install -r requirements.txt`
4. `python seed_data.py` (loads the sample data — safe to run again, use
   `--reset` if you want to wipe first)
5. `python app.py` and open `http://localhost:5000`

## The main queries

All in `queries.py`, run with parameters (no string concatenation into the
Cypher):

- `RECOMMEND_JOBS_FOR_CANDIDATE` — the 3-hop skill match described above.
- `PEER_RECOMMENDATIONS` — "people who applied where you applied also
  applied to..."
- `SKILL_GAP_FOR_JOB` — what's missing for one job, plus the shortest
  related-skill bridge if one exists.
- `CANDIDATE_NEIGHBORHOOD` — pulls the small subgraph the dashboard draws
  as a picture.

## Deploying

Pushed this to Railway — it auto-detects the Python app and uses the
`Procfile` (`web: gunicorn app:app`) to start it. Added the CognoDB env
vars (`NEO4J_URI`, `NEO4J_PASSWORD`, etc.) in Railway's Variables tab,
then ran `seed_data.py` once locally pointed at the same CognoDB instance
so the deployed app has data to show.

Live at: https://skillgraph-production-5aba.up.railway.app/

## If the database is down

Every API route catches connection/auth errors and returns a 503 with a
plain message instead of crashing. The frontend checks for that and shows
a "can't reach the database" box with a retry button instead of a blank
page.

## Screenshots

![Home / dashboard](Screenshots/1.png)
![Job recommendations](Screenshots/2.png)
![Skill gap view](Screenshots/3.png)
![Candidate neighborhood graph](Screenshots/4.png)
![Peer recommendations](Screenshots/5.png)
![Job detail page](Screenshots/6.png)

## Demo Video

[Watch the demo video](Screenshots/video.mp4)

