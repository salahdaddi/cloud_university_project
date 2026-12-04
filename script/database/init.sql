-- Idempotent : exécuté à chaque démarrage de l'application.

CREATE TABLE IF NOT EXISTS departments (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(120) NOT NULL UNIQUE,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS announcements (
    id           SERIAL PRIMARY KEY,
    title        VARCHAR(200) NOT NULL,
    content      TEXT NOT NULL,
    published_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

DO $$
BEGIN
    DELETE FROM departments
    WHERE name IN (
        'Faculté des Sciences',
        'Faculté de Technologie',
        'Faculté des Sciences de la Terre et de l’Énergie',
        'Faculté des Sciences Économiques et de Gestion',
        'Faculté de Droit et des Sciences Politiques',
        'Faculté des Lettres et des Langues',
        'Institut de Génie Électrique et Électronique',
        'Institut des Sciences Appliquées',
        'Institut de Gestion des Techniques Urbaines'
    );

    INSERT INTO departments (name, description) VALUES
    ('Faculté de Technologie', 'Formations et recherche dans les domaines de la technologie et de l’ingénierie.'),
    ('Faculté des Hydrocarbures et de la Chimie', 'Formations et recherche en hydrocarbures, énergie et chimie.'),
    ('Faculté des Lettres et des Langues', 'Formations en lettres, langues et sciences humaines.'),
    ('Faculté de Médecine', 'Formations et recherche dans les sciences médicales et de la santé.'),
    ('Faculté des Sciences', 'Formations et recherche en sciences fondamentales et appliquées.'),
    ('Faculté de Droit et des Sciences Politiques', 'Formations en droit et en sciences politiques.'),
    ('Faculté des Sciences Économiques, Commerciales et des Sciences de Gestion', 'Formations en sciences économiques, commerciales et de gestion.'),
    ('Institut de Génie Électrique et Électronique', 'Formations et recherche en génie électrique et électronique.'),
    ('Institut des Sciences et Techniques Appliquées', 'Formations appliquées et professionnalisantes en sciences et techniques.')
    ON CONFLICT (name) DO UPDATE
    SET description = EXCLUDED.description;


END $$;
