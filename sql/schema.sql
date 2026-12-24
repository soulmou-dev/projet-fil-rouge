-- ==============================================================================
-- SCHÉMA EN CONSTELLATION - ENTREPÔT DE DONNÉES ÉNERGÉTIQUES (MariaDB)
-- Convention : 100 % snake_case minuscule | Dimension dégénérée sur f_tarifs_france
-- ==============================================================================

CREATE DATABASE IF NOT EXISTS `etl_energy`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `etl_energy`;

-- ==============================================================================
-- 1. TABLES DE DIMENSIONS
-- ==============================================================================

CREATE TABLE IF NOT EXISTS `d_temps` (
  `code_date` INT NOT NULL,                       -- Format AAAAMM (ex: 202401)
  `mois` VARCHAR(20) NOT NULL,                    -- Janvier .. Décembre
  `annee` INT NOT NULL,
  `saison` VARCHAR(20) NOT NULL,                  -- Hiver, Printemps, Été, Automne
  PRIMARY KEY (`code_date`),
  INDEX `idx_temps_annee_saison` (`annee`, `saison`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `d_geographie` (
  `code_region` VARCHAR(10) NOT NULL,             -- Code INSEE région sur 2 caractères (ex: '84')
  `nom_region` VARCHAR(100) NOT NULL,
  `population` BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (`code_region`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `d_secteur` (
  `code_secteur` VARCHAR(10) NOT NULL,            -- RES, TER, IND, AGR, AUT
  `nom_secteur` VARCHAR(50) NOT NULL,             -- Résidentiel, Tertiaire, Industrie, Agricole, Autre
  PRIMARY KEY (`code_secteur`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `d_source_energie` (
  `code_source_energie` VARCHAR(20) NOT NULL,     -- NUC, SOL, EOL, HYD, BIO, THER_F, IMP, GAZ_N
  `nom_source` VARCHAR(100) NOT NULL,
  `type_energie` VARCHAR(30) NOT NULL,            -- 'Electricité' ou 'Gaz'
  `categorie` VARCHAR(50) NOT NULL,               -- 'Renouvelable' ou 'Non-Renouvelable'
  PRIMARY KEY (`code_source_energie`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==============================================================================
-- 2. TABLES DE FAITS (MODÈLE EN CONSTELLATION + CLÉS UNIQUES POUR UPSERT)
-- ==============================================================================

CREATE TABLE IF NOT EXISTS `f_consommation_electricite_france` (
  `id_conso_elec` INT NOT NULL AUTO_INCREMENT,
  `volume_mwh` DECIMAL(18,2) NOT NULL,
  `volume_par_habitant_mwh` DECIMAL(18,4) NOT NULL,
  `code_date` INT NOT NULL,
  `code_region` VARCHAR(10) NOT NULL,
  `code_secteur` VARCHAR(10) NOT NULL,
  `code_source_energie` VARCHAR(20) NOT NULL,
  PRIMARY KEY (`id_conso_elec`),
  UNIQUE KEY `uq_elec_fait` (`code_date`, `code_region`, `code_secteur`, `code_source_energie`),
  CONSTRAINT `fk_elec_date` FOREIGN KEY (`code_date`) REFERENCES `d_temps` (`code_date`),
  CONSTRAINT `fk_elec_region` FOREIGN KEY (`code_region`) REFERENCES `d_geographie` (`code_region`),
  CONSTRAINT `fk_elec_secteur` FOREIGN KEY (`code_secteur`) REFERENCES `d_secteur` (`code_secteur`),
  CONSTRAINT `fk_elec_source` FOREIGN KEY (`code_source_energie`) REFERENCES `d_source_energie` (`code_source_energie`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `f_consommation_gaz_france` (
  `id_conso_gaz` INT NOT NULL AUTO_INCREMENT,
  `volume_mwh` DECIMAL(18,2) NOT NULL,
  `volume_normalise_mwh` DECIMAL(18,2) NOT NULL,
  `volume_par_habitant_mwh` DECIMAL(18,4) NOT NULL,
  `code_date` INT NOT NULL,
  `code_region` VARCHAR(10) NOT NULL,
  `code_secteur` VARCHAR(10) NOT NULL,
  `code_source_energie` VARCHAR(20) NOT NULL,
  PRIMARY KEY (`id_conso_gaz`),
  UNIQUE KEY `uq_gaz_fait` (`code_date`, `code_region`, `code_secteur`, `code_source_energie`),
  CONSTRAINT `fk_gaz_date` FOREIGN KEY (`code_date`) REFERENCES `d_temps` (`code_date`),
  CONSTRAINT `fk_gaz_region` FOREIGN KEY (`code_region`) REFERENCES `d_geographie` (`code_region`),
  CONSTRAINT `fk_gaz_secteur` FOREIGN KEY (`code_secteur`) REFERENCES `d_secteur` (`code_secteur`),
  CONSTRAINT `fk_gaz_source` FOREIGN KEY (`code_source_energie`) REFERENCES `d_source_energie` (`code_source_energie`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `f_pollution_france` (
  `id_pollution` INT NOT NULL AUTO_INCREMENT,
  `emission_totale_co2_kg` DECIMAL(18,2) NOT NULL,
  `intensite_carbone_g_kwh` DECIMAL(10,2) NOT NULL,
  `code_date` INT NOT NULL,
  `code_region` VARCHAR(10) NOT NULL,
  `code_secteur` VARCHAR(10) NOT NULL,
  `code_source_energie` VARCHAR(20) NOT NULL,
  PRIMARY KEY (`id_pollution`),
  UNIQUE KEY `uq_poll_fait` (`code_date`, `code_region`, `code_secteur`, `code_source_energie`),
  CONSTRAINT `fk_poll_date` FOREIGN KEY (`code_date`) REFERENCES `d_temps` (`code_date`),
  CONSTRAINT `fk_poll_region` FOREIGN KEY (`code_region`) REFERENCES `d_geographie` (`code_region`),
  CONSTRAINT `fk_poll_secteur` FOREIGN KEY (`code_secteur`) REFERENCES `d_secteur` (`code_secteur`),
  CONSTRAINT `fk_poll_source` FOREIGN KEY (`code_source_energie`) REFERENCES `d_source_energie` (`code_source_energie`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `f_tarifs_france` (
  `id_tarif` INT NOT NULL AUTO_INCREMENT,
  `tarif_reglemente_mwh` DECIMAL(18,2) NOT NULL,  -- Prix moyen constaté en €/MWh (Eurostat * 1000)
  `type_energie` VARCHAR(30) NOT NULL,            -- Dimension dégénérée : 'Electricité' ou 'Gaz'
  `regime_taxe` VARCHAR(20) NOT NULL,             -- Dimension dégénérée : 'I_TAX' (TTC) ou 'X_TAX' (Hors TVA)
  `code_date` INT NOT NULL,
  `code_secteur` VARCHAR(10) NOT NULL,
  PRIMARY KEY (`id_tarif`),
  UNIQUE KEY `uq_tarif_fait` (`code_date`, `code_secteur`, `type_energie`, `regime_taxe`),
  CONSTRAINT `fk_tarifs_date` FOREIGN KEY (`code_date`) REFERENCES `d_temps` (`code_date`),
  CONSTRAINT `fk_tarifs_secteur` FOREIGN KEY (`code_secteur`) REFERENCES `d_secteur` (`code_secteur`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;