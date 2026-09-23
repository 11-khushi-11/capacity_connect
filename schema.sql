CREATE DATABASE IF NOT EXISTS capacity_connect;
USE capacity_connect;

CREATE TABLE users (
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(120) NOT NULL,
 email VARCHAR(180) UNIQUE NOT NULL,
 password_hash VARCHAR(255) NOT NULL,
 role ENUM('Trainee','Trainer','Admin') NOT NULL DEFAULT 'Trainee',
 status ENUM('Pending','Approved','Blocked') NOT NULL DEFAULT 'Pending',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE trainee_profiles (
 id INT AUTO_INCREMENT PRIMARY KEY,
 user_id INT UNIQUE NOT NULL,
 qualification TEXT,
 experience TEXT,
 interests TEXT,
 skills TEXT,
 certificates TEXT,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE courses (
 id INT AUTO_INCREMENT PRIMARY KEY,
 trainer_id INT,
 title VARCHAR(180) NOT NULL,
 category VARCHAR(100),
 description TEXT,
 level VARCHAR(50),
 duration VARCHAR(50),
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(trainer_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE enrollments (
 id INT AUTO_INCREMENT PRIMARY KEY,
 trainee_id INT NOT NULL,
 course_id INT NOT NULL,
 progress INT DEFAULT 0,
 enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY unique_enrollment(trainee_id,course_id),
 FOREIGN KEY(trainee_id) REFERENCES users(id) ON DELETE CASCADE,
 FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE materials (
 id INT AUTO_INCREMENT PRIMARY KEY,
 course_id INT NOT NULL,
 trainer_id INT,
 title VARCHAR(180) NOT NULL,
 type VARCHAR(40),
 url TEXT,
 uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE,
 FOREIGN KEY(trainer_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE questions (
 id INT AUTO_INCREMENT PRIMARY KEY,
 course_id INT NOT NULL,
 question TEXT NOT NULL,
 option_a VARCHAR(500), option_b VARCHAR(500),
 option_c VARCHAR(500), option_d VARCHAR(500),
 answer CHAR(1) NOT NULL,
 deadline DATETIME NULL,
 FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE assessment_results (
 id INT AUTO_INCREMENT PRIMARY KEY,
 trainee_id INT NOT NULL,
 course_id INT NOT NULL,
 score INT NOT NULL,
 total INT NOT NULL,
 attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(trainee_id) REFERENCES users(id) ON DELETE CASCADE,
 FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE certificates (
 id INT AUTO_INCREMENT PRIMARY KEY,
 trainee_id INT NOT NULL,
 course_id INT NOT NULL,
 certificate_no VARCHAR(100) UNIQUE,
 issued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(trainee_id) REFERENCES users(id) ON DELETE CASCADE,
 FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE announcements (
 id INT AUTO_INCREMENT PRIMARY KEY,
 title VARCHAR(180) NOT NULL,
 body TEXT NOT NULL,
 kind VARCHAR(50) DEFAULT 'Announcement',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE achievements (
 id INT AUTO_INCREMENT PRIMARY KEY,
 title VARCHAR(180) NOT NULL,
 body TEXT NOT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Demo Admin:
-- Generate a password hash using Python:
-- python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('Admin@123'))"
-- Then insert it below.
-- INSERT INTO users(name,email,password_hash,role,status)
-- VALUES('System Admin','admin@capacityconnect.local','PASTE_HASH_HERE','Admin','Approved');
