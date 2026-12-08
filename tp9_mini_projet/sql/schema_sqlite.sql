-- Schéma SQLite de la boutique (base embarquée : un simple fichier boutique.db)
-- Utilisable à la main : sqlite3 boutique.db < sql/schema_sqlite.sql

CREATE TABLE IF NOT EXISTS produits (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nom   TEXT    NOT NULL CHECK (length(trim(nom)) BETWEEN 1 AND 100),
    prix  REAL    NOT NULL CHECK (prix > 0)
);

CREATE TABLE IF NOT EXISTS clients (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    nom    TEXT    NOT NULL CHECK (length(trim(nom)) BETWEEN 1 AND 100),
    -- COLLATE NOCASE : « Alice@x.fr » et « alice@x.fr » sont le même e-mail
    email  TEXT    NOT NULL UNIQUE COLLATE NOCASE CHECK (length(email) <= 254)
);
