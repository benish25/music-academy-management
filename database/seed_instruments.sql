-- Default instruments for Music Academy Management System
INSERT INTO instruments (name, description, is_active) VALUES
    ('Keyboard', 'Electronic keyboard and synthesizer training', TRUE),
    ('Piano', 'Classical and contemporary acoustic/digital piano', TRUE),
    ('Guitar', 'Acoustic, classical, and electric guitar', TRUE),
    ('Violin', 'Classical and contemporary violin techniques', TRUE),
    ('Drums', 'Acoustic drum kit and percussion rhythm training', TRUE),
    ('Flute', 'Bansuri and Western concert flute', TRUE),
    ('Vocal', 'Classical, contemporary, and playback vocal training', TRUE),
    ('Other', 'Other musical instruments and specialized ensembles', TRUE)
ON CONFLICT (name) DO NOTHING;
