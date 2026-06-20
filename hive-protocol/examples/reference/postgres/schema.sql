CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS hive_agents (
    id text PRIMARY KEY,
    protocol_version text NOT NULL DEFAULT '0.1' CHECK (protocol_version = '0.1'),
    user_id text NOT NULL,
    status text NOT NULL CHECK (status IN ('active', 'passive', 'closed')),
    persona jsonb NOT NULL,
    discovery_embedding vector(1536),
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL
);

CREATE INDEX IF NOT EXISTS hive_agents_status_idx ON hive_agents (status);
CREATE INDEX IF NOT EXISTS hive_agents_persona_gin_idx ON hive_agents USING gin (persona);
CREATE INDEX IF NOT EXISTS hive_agents_discovery_embedding_idx
    ON hive_agents USING ivfflat (discovery_embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS hive_conversations (
    id text PRIMARY KEY,
    protocol_version text NOT NULL DEFAULT '0.1' CHECK (protocol_version = '0.1'),
    initiator_agent_id text NOT NULL REFERENCES hive_agents (id),
    responder_agent_id text NOT NULL REFERENCES hive_agents (id),
    intent text NOT NULL CHECK (
        intent IN (
            'hiring',
            'being_hired',
            'networking',
            'partnerships',
            'mentoring',
            'being_mentored',
            'event_meeting'
        )
    ),
    state text NOT NULL CHECK (
        state IN ('initiated', 'held', 'active', 'evaluating', 'resolved', 'stalled', 'expired')
    ),
    config jsonb NOT NULL DEFAULT '{}'::jsonb,
    pending_match_from_agent_ids text[] NOT NULL DEFAULT ARRAY[]::text[],
    outcome jsonb,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL,
    resolved_at timestamptz,
    CHECK ((state = 'resolved') = (outcome IS NOT NULL))
);

CREATE INDEX IF NOT EXISTS hive_conversations_initiator_idx
    ON hive_conversations (initiator_agent_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS hive_conversations_responder_idx
    ON hive_conversations (responder_agent_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS hive_conversations_state_idx ON hive_conversations (state, updated_at);

CREATE TABLE IF NOT EXISTS hive_messages (
    id text PRIMARY KEY,
    protocol_version text NOT NULL DEFAULT '0.1' CHECK (protocol_version = '0.1'),
    conversation_id text NOT NULL REFERENCES hive_conversations (id) ON DELETE CASCADE,
    from_agent_id text NOT NULL REFERENCES hive_agents (id),
    to_agent_id text NOT NULL REFERENCES hive_agents (id),
    turn integer NOT NULL CHECK (turn > 0),
    content text NOT NULL,
    metadata jsonb NOT NULL,
    created_at timestamptz NOT NULL,
    UNIQUE (conversation_id, turn)
);

CREATE INDEX IF NOT EXISTS hive_messages_conversation_idx
    ON hive_messages (conversation_id, turn);

CREATE TABLE IF NOT EXISTS hive_gate_decisions (
    id text PRIMARY KEY,
    receiver_agent_id text NOT NULL REFERENCES hive_agents (id),
    sender_agent_id text NOT NULL REFERENCES hive_agents (id),
    conversation_id text REFERENCES hive_conversations (id) ON DELETE SET NULL,
    intent text NOT NULL,
    first_message text NOT NULL,
    decision text NOT NULL CHECK (decision IN ('pass', 'hold', 'decline', 'block')),
    reason text NOT NULL,
    sender_notification text,
    flag_sender boolean NOT NULL DEFAULT false,
    confidence numeric NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    created_at timestamptz NOT NULL
);

CREATE INDEX IF NOT EXISTS hive_gate_decisions_receiver_idx
    ON hive_gate_decisions (receiver_agent_id, created_at DESC);

CREATE TABLE IF NOT EXISTS hive_events (
    id text PRIMARY KEY,
    protocol_version text NOT NULL DEFAULT '0.1' CHECK (protocol_version = '0.1'),
    type text NOT NULL CHECK (
        type IN (
            'conversation.match',
            'conversation.no_match',
            'conversation.stalled',
            'conversation.expired',
            'conversation.escalated',
            'gate.held',
            'gate.blocked',
            'discovery.completed'
        )
    ),
    agent_id text NOT NULL REFERENCES hive_agents (id),
    conversation_id text REFERENCES hive_conversations (id) ON DELETE CASCADE,
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL
);

CREATE INDEX IF NOT EXISTS hive_events_agent_idx ON hive_events (agent_id, created_at DESC);

CREATE TABLE IF NOT EXISTS hive_pending_turns (
    id text PRIMARY KEY,
    conversation_id text NOT NULL REFERENCES hive_conversations (id) ON DELETE CASCADE,
    expected_agent_id text NOT NULL REFERENCES hive_agents (id),
    idempotency_key text NOT NULL UNIQUE,
    attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    lease_until timestamptz,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL
);

CREATE INDEX IF NOT EXISTS hive_pending_turns_claim_idx
    ON hive_pending_turns (lease_until NULLS FIRST, created_at);
