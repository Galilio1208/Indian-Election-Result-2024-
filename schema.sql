-- Column order matches the supplied CSV headers. Source sequence numbers
-- in the winners file restart within each party.
PRAGMA foreign_keys = ON;

CREATE TABLE states (
    state_id TEXT PRIMARY KEY,
    state TEXT UNIQUE NOT NULL
);

CREATE TABLE partywise_results (
    party TEXT UNIQUE NOT NULL,
    won INTEGER CHECK (won > 0),
    party_id TEXT PRIMARY KEY
);

CREATE TABLE constituencywise_results (
    sequence INTEGER CHECK (sequence > 0),
    parliament TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    winner TEXT NOT NULL,
    winner_votes INTEGER CHECK (winner_votes >= 0),
    margin INTEGER CHECK (margin >= 0),
    seat_id TEXT PRIMARY KEY,
    party_id TEXT REFERENCES partywise_results,
    UNIQUE (party_id, sequence)
);

CREATE TABLE statewise_results (
    constituency TEXT NOT NULL,
    number INTEGER CHECK (number > 0),
    parliament TEXT UNIQUE NOT NULL,
    leader TEXT NOT NULL,
    trailing TEXT NOT NULL,
    margin INTEGER CHECK (margin >= 0),
    status TEXT CHECK (status IN ('Result Declared', 'Uncontested')),
    state_id TEXT REFERENCES states,
    raw_state TEXT NOT NULL,
    PRIMARY KEY (state_id, number)
);

CREATE TABLE constituencywise_details (
    serial INTEGER CHECK (serial > 0),
    candidate TEXT NOT NULL,
    party TEXT NOT NULL,
    evm INTEGER CHECK (evm >= 0),
    postal INTEGER CHECK (postal >= 0),
    votes INTEGER CHECK (votes = evm + postal),
    vote_pct REAL CHECK (vote_pct BETWEEN 0 AND 100),
    seat_id TEXT REFERENCES constituencywise_results,
    PRIMARY KEY (seat_id, serial),
    CHECK ((candidate = 'NOTA') = (party = 'None of the Above'))
);
