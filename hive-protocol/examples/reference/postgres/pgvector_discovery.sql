-- Parameters:
--   :requesting_agent_id text
--   :query_embedding vector(1536)
--   :limit integer
--   :min_compatibility numeric
--   :excluded_agent_ids text[]
--   :role_types text[]
--   :industries text[]
--   :seniority text[]
--   :countries text[]
--   :cities text[]
--   :include_remote boolean

WITH eligible_agents AS (
    SELECT
        id,
        persona,
        discovery_embedding,
        1 - (discovery_embedding <=> :query_embedding) AS relevance_score
    FROM hive_agents
    WHERE status IN ('active', 'passive')
      AND id <> :requesting_agent_id
      AND NOT (id = ANY(:excluded_agent_ids))
      AND discovery_embedding IS NOT NULL
),
structured_filtered AS (
    SELECT
        id,
        persona,
        relevance_score,
        CASE
            WHEN COALESCE(array_length(:role_types, 1), 0) > 0
             AND NOT ((persona #> '{discovery,roleTypes}') ?| :role_types)
                THEN 0.75
            WHEN COALESCE(array_length(:industries, 1), 0) > 0
             AND NOT ((persona #> '{discovery,industries}') ?| :industries)
                THEN 0.75
            WHEN COALESCE(array_length(:seniority, 1), 0) > 0
             AND NOT ((persona #> '{discovery,seniority}') ?| :seniority)
                THEN 0.80
            WHEN COALESCE(array_length(:countries, 1), 0) > 0
             AND NOT ((persona #> '{discovery,countries}') ?| :countries)
             AND NOT (:include_remote AND (persona #>> '{discovery,remoteFriendly}')::boolean)
                THEN 0.70
            WHEN COALESCE(array_length(:cities, 1), 0) > 0
             AND NOT ((persona #> '{discovery,cities}') ?| :cities)
             AND NOT (:include_remote AND (persona #>> '{discovery,remoteFriendly}')::boolean)
                THEN 0.70
            ELSE 1.00
        END AS compatibility_score
    FROM eligible_agents
)
SELECT
    id AS agent_id,
    relevance_score,
    compatibility_score,
    ARRAY['Semantic similarity and structured filters evaluated'] AS match_reasons
FROM structured_filtered
WHERE compatibility_score >= :min_compatibility
ORDER BY compatibility_score DESC, relevance_score DESC
LIMIT :limit;
