CREATE TABLE IF NOT EXISTS student (
    id INT PRIMARY KEY,
    registration VARCHAR(32) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    title VARCHAR(120) NOT NULL
);

INSERT INTO student (id, registration, full_name, title)
VALUES (1, 'SP22-BCS-108', 'Abidurahman Shinwari', 'SP22-BCS-108 Notes')
ON DUPLICATE KEY UPDATE
    registration = VALUES(registration),
    full_name = VALUES(full_name),
    title = VALUES(title);

CREATE TABLE IF NOT EXISTS notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(120) NOT NULL,
    body VARCHAR(500) NOT NULL
);

INSERT INTO notes (title, body)
SELECT 'Welcome note', 'This note is stored in MySQL.'
WHERE NOT EXISTS (SELECT 1 FROM notes WHERE title = 'Welcome note');

INSERT INTO notes (title, body)
SELECT 'Cluster lab', 'Watch the pod count while running the load test.'
WHERE NOT EXISTS (SELECT 1 FROM notes WHERE title = 'Cluster lab');
