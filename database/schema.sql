-- Kept in their own schema so they don't clash with any other tables in the database.
CREATE SCHEMA IF NOT EXISTS hr;

CREATE TABLE IF NOT EXISTS hr.employees (
    employee_id VARCHAR(10)  PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    department  VARCHAR(60)  NOT NULL,
    designation VARCHAR(100) NOT NULL,
    email       VARCHAR(255) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS hr.leave_balances (
    employee_id  VARCHAR(10) PRIMARY KEY REFERENCES hr.employees(employee_id) ON DELETE CASCADE,
    casual_leave INTEGER NOT NULL CHECK (casual_leave >= 0),
    sick_leave   INTEGER NOT NULL CHECK (sick_leave   >= 0),
    earned_leave INTEGER NOT NULL CHECK (earned_leave >= 0)
);

CREATE TABLE IF NOT EXISTS hr.support_tickets (
    ticket_id   SERIAL PRIMARY KEY,
    employee_id VARCHAR(10) NOT NULL REFERENCES hr.employees(employee_id) ON DELETE CASCADE,
    category    VARCHAR(10) NOT NULL CHECK (category IN ('HR', 'IT')),
    description TEXT        NOT NULL,
    status      VARCHAR(20) NOT NULL DEFAULT 'open'
                CHECK (status IN ('open', 'in_progress', 'resolved', 'closed')),
    created_at  TIMESTAMP   NOT NULL DEFAULT now()
);
