"""
app.py

SkillGraph - candidate/job matching app on top of CognoDB.

To run locally:
    python app.py
"""

import os
from flask import Flask, jsonify, render_template, request

try:
    from dotenv import load_dotenv
    load_dotenv()  # loads .env if it exists, only matters for local dev
except ImportError:
    pass

import queries
from db import DatabaseUnavailableError, run_query

app = Flask(__name__)


# if the db is down/unreachable, send back a 503 with a message instead of
# crashing with a stack trace. the frontend checks for this and shows a
# "can't reach the database" box.
@app.errorhandler(DatabaseUnavailableError)
def handle_db_error(err):
    return jsonify({"error": "database_unavailable", "message": str(err)}), 503


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/candidates")
def api_candidates():
    return jsonify(run_query(queries.LIST_CANDIDATES))


@app.route("/api/jobs")
def api_jobs():
    skill_filter = request.args.get("skill")
    if skill_filter:
        return jsonify(run_query(queries.SEARCH_JOBS_BY_SKILL_NAME, {"term": skill_filter}))
    return jsonify(run_query(queries.LIST_JOBS))


@app.route("/api/candidates/<candidate_id>")
def api_candidate_profile(candidate_id):
    rows = run_query(queries.CANDIDATE_PROFILE, {"candidate_id": candidate_id})
    if not rows or rows[0]["id"] is None:
        return jsonify({"error": "not_found"}), 404
    return jsonify(rows[0])


@app.route("/api/candidates/<candidate_id>/recommendations")
def api_recommendations(candidate_id):
    limit = request.args.get("limit", default=10, type=int)
    rows = run_query(queries.RECOMMEND_JOBS_FOR_CANDIDATE, {"candidate_id": candidate_id, "limit": limit})
    return jsonify(rows)


@app.route("/api/candidates/<candidate_id>/peer-recommendations")
def api_peer_recommendations(candidate_id):
    limit = request.args.get("limit", default=5, type=int)
    rows = run_query(queries.PEER_RECOMMENDATIONS, {"candidate_id": candidate_id, "limit": limit})
    return jsonify(rows)


@app.route("/api/candidates/<candidate_id>/skill-gap/<job_id>")
def api_skill_gap(candidate_id, job_id):
    rows = run_query(queries.SKILL_GAP_FOR_JOB, {"candidate_id": candidate_id, "job_id": job_id})
    return jsonify(rows)


@app.route("/api/candidates/<candidate_id>/graph")
def api_candidate_graph(candidate_id):
    """
    Builds a small nodes/edges list for the graph picture on the dashboard.
    The Cypher query pulls back the candidate + their skills + related
    skills + jobs that need those skills + the companies behind those jobs,
    all in one go, and this function just reshapes that into something
    the frontend can loop over and draw.
    """
    rows = run_query(queries.CANDIDATE_NEIGHBORHOOD, {"candidate_id": candidate_id})
    if not rows or rows[0]["c"] is None:
        return jsonify({"error": "not_found"}), 404

    row = rows[0]
    nodes = {}
    edges = []

    def add_node(node, label, group):
        node_key = label + ":" + str(node.get("id") or node.get("name"))
        if node_key not in nodes:
            nodes[node_key] = {
                "id": node_key,
                "label": node.get("name") or node.get("title"),
                "group": group,
            }
        return node_key

    candidate_key = add_node(row["c"], "Candidate", "candidate")

    for skill in row["skills"] or []:
        if skill is None:
            continue
        skill_key = add_node(skill, "Skill", "skill")
        edges.append({"source": candidate_key, "target": skill_key, "type": "HAS_SKILL"})

    for related in row["related_skills"] or []:
        if related is None:
            continue
        related_key = add_node(related, "Skill", "skill-related")
        edges.append({"source": candidate_key, "target": related_key, "type": "RELATED_TO", "dashed": True})

    for job in row["jobs"] or []:
        if job is None:
            continue
        job_key = add_node(job, "Job", "job")
        for skill in row["skills"] or []:
            if skill is not None:
                edges.append({"source": job_key, "target": "Skill:" + skill["name"], "type": "REQUIRES_SKILL"})

    for company in row["companies"] or []:
        if company is None:
            continue
        company_key = add_node(company, "Company", "company")
        for job in row["jobs"] or []:
            if job is not None:
                edges.append({"source": "Job:" + job["id"], "target": company_key, "type": "POSTED_BY"})

    return jsonify({"nodes": list(nodes.values()), "edges": edges})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
