"""INT-3: Knowledge Graph Service using Neo4j.

Extracts entities and relationships from text using an LLM and
stores them in a Neo4j database for graph queries.
"""

import os
import json
from neo4j import GraphDatabase
from logs import logger

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")


class GraphService:
    def __init__(self):
        self.driver = None
        self._connect()

    def _connect(self):
        try:
            self.driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
            logger.info("Connected to Neo4j database.")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")

    def close(self):
        if self.driver is not None:
            self.driver.close()

    async def extract_and_store_entities(self, text: str, api_key: str, provider: str = "openai"):
        """Extract entities and relationships from text and store them in Neo4j."""
        if not self.driver:
            logger.warning("Neo4j not connected, skipping entity extraction.")
            return

        system_prompt = """You are an expert at extracting knowledge graphs from text.
Extract entities and the relationships between them from the provided text.
Return the result as a JSON object with this exact structure:
{
  "entities": [{"id": "EntityName", "label": "Person/Organization/Concept", "properties": {"desc": "..."}}],
  "relationships": [{"source": "Entity1", "target": "Entity2", "type": "WORKS_FOR", "properties": {"context": "..."}}]
}
Only extract the most important facts. Keep labels and relationship types uppercase with underscores (e.g., IS_PART_OF).
"""

        try:
            if provider == "openai":
                import openai
                client = openai.AsyncOpenAI(api_key=api_key)
                response = await client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": text}
                    ],
                    temperature=0.1,
                    response_format={"type": "json_object"},
                )
                
                graph_data = json.loads(response.choices[0].message.content)
                self._store_graph(graph_data)
                
        except Exception as e:
            logger.error(f"Entity extraction failed: {e}")

    def _store_graph(self, data: dict):
        """Execute Cypher queries to store the graph data."""
        entities = data.get("entities", [])
        relationships = data.get("relationships", [])

        if not entities and not relationships:
            return

        with self.driver.session() as session:
            for entity in entities:
                query = f"""
                MERGE (e:{entity['label']} {{id: $id}})
                SET e += $properties
                """
                session.run(query, id=entity["id"], properties=entity.get("properties", {}))

            for rel in relationships:
                # MATCH source and target, then MERGE relationship
                query = f"""
                MATCH (source {{id: $source}})
                MATCH (target {{id: $target}})
                MERGE (source)-[r:{rel['type']}]->(target)
                SET r += $properties
                """
                session.run(
                    query, 
                    source=rel["source"], 
                    target=rel["target"], 
                    properties=rel.get("properties", {})
                )

        logger.info(f"Stored {len(entities)} entities and {len(relationships)} relationships in Neo4j.")

    async def query_graph(self, query: str) -> str:
        """Execute a raw Cypher query and return results as string."""
        if not self.driver:
            return "Neo4j graph database is not connected."
            
        try:
            with self.driver.session() as session:
                result = session.run(query)
                records = [record.data() for record in result]
                return json.dumps(records)
        except Exception as e:
            return f"Cypher query error: {str(e)}"

graph_service = GraphService()
