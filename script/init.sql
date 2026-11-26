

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

    INSERT INTO departments (name, description) VALUES
    ('Faculté des Sciences', 'Campus sud — Boumerdès. Départements : Mathématiques, Physique, Chimie, Informatique, Biologie et Langues étrangères.'),
    ('Faculté de Technologie', 'Campus ouest — Boumerdès. Domaines : génie des procédés, technologie alimentaire, environnement, mécanique, énergétique, maintenance, matériaux et génie civil.'),
    ('Faculté des Hydrocarbures et de la Chimie', 'Campus nord — Boumerdès. Formations et recherche dans les hydrocarbures, la chimie et les procédés.'),
    ('Faculté des Sciences Économiques, Commerciales et des Sciences de Gestion', 'Campus nord — Boumerdès. Départements : Sciences de Gestion, Sciences Commerciales et Sciences Économiques.'),
    ('Faculté de Droit et des Sciences Politiques', 'Campus de Boudouaou. Départements : Droit public, Droit privé et Sciences politiques.'),
    ('Faculté des Lettres et des Langues', 'Campus de Boudouaou. Départements : Lettres arabes, Français et Anglais.'),
    ('Institut de Génie Électrique et Électronique', 'Campus centre — Boumerdès. Départements : Enseignement de base, Électronique, Automatique et Électrotechnique.'),
    ('Institut des Sciences et Techniques Appliquées', 'Institut de l’Université M’Hamed Bougara de Boumerdès.')
    ON CONFLICT (name) DO NOTHING;

END $$;
