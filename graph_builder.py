import json
from neo4j import GraphDatabase

# Neo4j connection
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "password123"

driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))


def create_clause(tx, section, title, risk):

    query = """
    MERGE (c:Clause {section:$section})
    SET c.title=$title,
        c.risk_level=$risk
    """

    tx.run(query, section=section, title=title, risk=risk)


def load_json():

    with open("output/structured.json") as f:
        data = json.load(f)

    clauses = []

    for chunk in data:

        # remove markdown wrappers
        clean = chunk.replace("```json", "").replace("```", "").strip()

        parsed = json.loads(clean)

        for clause in parsed.get("clauses", []):
            clauses.append(clause)

    return clauses
def create_risk_relation(tx, section, risk):

    query = """
    MERGE (r:Risk {level:$risk})
    WITH r
    MATCH (c:Clause {section:$section})
    MERGE (c)-[:HAS_RISK]->(r)
    """

    tx.run(query, section=section, risk=risk)
def create_relationship(tx, section1, section2):

    query = """
    MATCH (a:Clause {section:$section1})
    MATCH (b:Clause {section:$section2})
    MERGE (a)-[:NEXT_CLAUSE]->(b)
    """

    tx.run(query, section1=section1, section2=section2)

def build_graph():

    clauses = load_json()

    with driver.session() as session:

        for i, clause in enumerate(clauses):

            section = clause.get("section","Unknown")
            title = clause.get("title","")
            risk = clause.get("risk_level","Low")

            session.execute_write(create_clause, section, title, risk)
            session.execute_write(create_risk_relation, section, risk)
            # create relationship with next clause
            if i < len(clauses)-1:

                next_section = clauses[i+1].get("section")

                session.execute_write(
                    create_relationship,
                    section,
                    next_section
                )

    print("Graph construction complete")


if __name__ == "__main__":
    build_graph()