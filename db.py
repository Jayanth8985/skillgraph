"""
db.py

Handles the connection to CognoDB. CognoDB uses the same Bolt protocol as
Neo4j so I'm just using the regular neo4j python driver here, nothing special.

Connection info comes from environment variables (NEO4J_URI, NEO4J_USER,
NEO4J_PASSWORD) so I don't accidentally commit my password to GitHub.
"""

import os
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, AuthError

_driver = None


class DatabaseUnavailableError(Exception):
    pass


def get_driver():
    global _driver
    if _driver is not None:
        return _driver

    uri = os.environ.get("NEO4J_URI")
    user = os.environ.get("NEO4J_USER", "cognodb")
    password = os.environ.get("NEO4J_PASSWORD")

    if not uri or not password:
        raise DatabaseUnavailableError(
            "NEO4J_URI / NEO4J_PASSWORD are not set. Copy .env.example to "
            ".env and fill in your CognoDB details."
        )

    try:
        _driver = GraphDatabase.driver(uri, auth=(user, password))
        _driver.verify_connectivity()
    except AuthError:
        raise DatabaseUnavailableError("Login to the database failed, double check NEO4J_PASSWORD.")
    except ServiceUnavailable:
        raise DatabaseUnavailableError("Could not reach the database. Is the CognoDB instance running?")

    return _driver


def run_query(query, parameters=None):
    """Runs one Cypher query with parameters and gives back a plain list of dicts."""
    driver = get_driver()
    with driver.session() as session:
        try:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]
        except (ServiceUnavailable, AuthError):
            raise DatabaseUnavailableError("Lost connection to the database mid-query.")


def close_driver():
    global _driver
    if _driver:
        _driver.close()
        _driver = None
