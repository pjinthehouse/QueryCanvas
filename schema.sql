PRAGMA foreign_keys=ON;
CREATE TABLE artists(artist_id INTEGER PRIMARY KEY,artist TEXT UNIQUE,nation TEXT);
CREATE TABLE movements(movement_id INTEGER PRIMARY KEY,movement TEXT UNIQUE);
CREATE TABLE artworks(id INTEGER PRIMARY KEY,title TEXT,year INTEGER,
 artist_id INTEGER REFERENCES artists,movement_id INTEGER REFERENCES movements,
 w INTEGER,h INTEGER,source TEXT,wikidata TEXT);
CREATE TABLE pixels(id INTEGER REFERENCES artworks,x INTEGER,y INTEGER,
 red INTEGER,green INTEGER,blue INTEGER,brightness INTEGER,
 PRIMARY KEY(id,y,x)) WITHOUT ROWID;
CREATE TABLE stats(id INTEGER PRIMARY KEY REFERENCES artworks,lum REAL,r REAL,g REAL,b REAL);
CREATE VIEW catalog AS SELECT id,title,artist,nation,movement,year,w,h,lum,r,g,b
 FROM artworks JOIN artists USING(artist_id) JOIN movements USING(movement_id) JOIN stats USING(id);
