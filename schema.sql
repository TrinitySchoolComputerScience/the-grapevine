PRAGMA foreign_keys = ON; 

/* Players */
CREATE TABLE IF NOT EXISTS agents (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL,
 portrait BLOB,
 portrait_type TEXT,
 dedication_value INTEGER DEFAULT 0
);

/* Years */
CREATE TABLE IF NOT EXISTS years (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER UNIQUE NOT NULL
);

/* A Player's Season */
CREATE TABLE IF NOT EXISTS agent_years (
    agent_id INTEGER NOT NULL,
    year_id INTEGER NOT NULL,
    placement INTEGER,
    survival_time_secs INTEGER,

    PRIMARY KEY (agent_id, year_id),

    FOREIGN KEY (agent_id) REFERENCES agents(id),
    FOREIGN KEY (year_id) REFERENCES years(id)
);

/* Tags */
CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT, 
    year_id INTEGER NOT NULL,
    tagger_id INTEGER NOT NULL,
    target_id INTEGER NOT NULL,
    timestamp TEXT,

    FOREIGN KEY (year_id) REFERENCES years(id),
    FOREIGN KEY (tagger_id) REFERENCES agents(id),
    FOREIGN KEY (target_id) REFERENCES agents(id)
);

/* Accounts */
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER UNIQUE,
    google_sub TEXT UNIQUE NOT NULL,
    email TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user'
        CHECK (role IN ('user', 'admin')),

    FOREIGN KEY (agent_id) REFERENCES agents(id)
);


