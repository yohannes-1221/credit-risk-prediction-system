CREATE DATABASE IF NOT EXISTS credit_risk_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE credit_risk_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    username VARCHAR(80) NOT NULL UNIQUE,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'loan_officer') NOT NULL DEFAULT 'loan_officer',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS applicants (
    id INT AUTO_INCREMENT PRIMARY KEY,
    applicant_code VARCHAR(30) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    age INT NOT NULL,
    gender VARCHAR(20) NOT NULL,
    education VARCHAR(60) NOT NULL,
    home_ownership VARCHAR(40) NOT NULL,
    person_income DECIMAL(12, 2) NOT NULL,
    employee_experience INT NOT NULL DEFAULT 0,
    credit_history INT NOT NULL DEFAULT 0,
    credit_score INT NOT NULL DEFAULT 650,
    previous_loan VARCHAR(20) NOT NULL DEFAULT 'No',
    created_by INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_applicants_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS loan_applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    application_code VARCHAR(30) NOT NULL UNIQUE,
    applicant_id INT NOT NULL,
    loan_amount DECIMAL(12, 2) NOT NULL,
    loan_duration_months INT NOT NULL DEFAULT 12,
    loan_intent VARCHAR(60) NOT NULL,
    loan_interest_rate DECIMAL(5, 2) NOT NULL,
    loan_percentage DECIMAL(6, 4) NOT NULL,
    status ENUM('Pending', 'Approved', 'Rejected', 'Under Review') NOT NULL DEFAULT 'Pending',
    submitted_by INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_loans_applicant FOREIGN KEY (applicant_id) REFERENCES applicants(id) ON DELETE CASCADE,
    CONSTRAINT fk_loans_user FOREIGN KEY (submitted_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    loan_application_id INT NULL,
    applicant_id INT NOT NULL,
    model_name VARCHAR(80) NOT NULL DEFAULT 'Random Forest',
    predicted_class TINYINT(1) NOT NULL,
    default_probability DECIMAL(6, 4) NOT NULL,
    risk_category ENUM('Low Risk', 'Medium Risk', 'High Risk') NOT NULL,
    officer_decision VARCHAR(40) NULL,
    notes TEXT NULL,
    predicted_by INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_pred_loan FOREIGN KEY (loan_application_id) REFERENCES loan_applications(id) ON DELETE SET NULL,
    CONSTRAINT fk_pred_applicant FOREIGN KEY (applicant_id) REFERENCES applicants(id) ON DELETE CASCADE,
    CONSTRAINT fk_pred_user FOREIGN KEY (predicted_by) REFERENCES users(id) ON DELETE SET NULL
);
