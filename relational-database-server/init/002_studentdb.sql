CREATE DATABASE IF NOT EXISTS studentdb;
USE studentdb;

CREATE TABLE students (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id VARCHAR(10) UNIQUE NOT NULL,
    fullname VARCHAR(100) NOT NULL,
    dob DATE,
    major VARCHAR(50)
);

INSERT INTO students (student_id, fullname, dob, major) VALUES
('SV001', 'Nguyen Van An', '2002-01-15', 'Computer Science'),
('SV002', 'Tran Thi Binh', '2002-05-20', 'Software Engineering'),
('SV003', 'Le Van Cuong', '2001-11-30', 'Data Science');
