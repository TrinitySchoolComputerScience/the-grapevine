PRAGMA foreign_keys = ON; 

/* Players */
CREATE TABLE IF NOT EXISTS agents (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL,
 portrait BLOB,
 portrait_type TEXT,
);

/* Years */
CREATE TABLE IF NOT EXISTS years (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER UNIQUE NOT NULL,
    total_agents INTEGER
);

/* A Player's Season */
CREATE TABLE IF NOT EXISTS agent_years (
    agent_id INTEGER NOT NULL,
    year_id INTEGER NOT NULL,
    placement INTEGER,
    tagged_on TEXT,
    tagged_by TEXT,

    PRIMARY KEY (agent_id, year_id),
    FOREIGN KEY (agent_id) REFERENCES agents(id),
    FOREIGN KEY (year_id) REFERENCES years(id)
);

/* Tags */
CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT, 
    year_id INTEGER NOT NULL,
    agent_id INTEGER NOT NULL,
    target_name INTEGER NOT NULL,
    timestamp TEXT,

    FOREIGN KEY (year_id) REFERENCES years(id),
    FOREIGN KEY (agent_id) REFERENCES agents(id),
);

/* Spider Chart */
CREATE TABLE IF NOT EXISTS stats (
    agent_id INTEGER NOT NULL,
    year_id INTEGER,
    dedication REAL, 
    PRIMARY KEY (agent_id, year_id)
 
    FOREIGN KEY (agent_id) REFERENCES agents(id),
    FOREIGN KEY (year_id) REFERENCES years(id)
)


