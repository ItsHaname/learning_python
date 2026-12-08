-- Schéma MySQL de la boutique (base distante, serveur MySQL 8.0.16+)
-- Utilisable à la main : mysql -u <utilisateur> -p < sql/schema_mysql.sql
-- (la base "boutique" doit exister : CREATE DATABASE boutique CHARACTER SET utf8mb4;)

CREATE TABLE IF NOT EXISTS produits (
    id    INT UNSIGNED  NOT NULL AUTO_INCREMENT PRIMARY KEY,
    nom   VARCHAR(100)  NOT NULL,
    -- DECIMAL et non FLOAT : un prix doit être exact au centime
    prix  DECIMAL(10,2) NOT NULL,
    CONSTRAINT chk_produits_nom  CHECK (CHAR_LENGTH(TRIM(nom)) > 0),
    CONSTRAINT chk_produits_prix CHECK (prix > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS clients (
    id     INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    nom    VARCHAR(100) NOT NULL,
    -- la collation utf8mb4_0900_ai_ci compare sans tenir compte de la casse
    email  VARCHAR(254) NOT NULL,
    CONSTRAINT uq_clients_email UNIQUE (email),
    CONSTRAINT chk_clients_nom  CHECK (CHAR_LENGTH(TRIM(nom)) > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
