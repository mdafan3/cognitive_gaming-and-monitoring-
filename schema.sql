-- PostgreSQL schema for Smriti (the Flask app creates these automatically; use this for manual setup)
CREATE TABLE users (
  id SERIAL PRIMARY KEY, username VARCHAR(60) UNIQUE NOT NULL, name VARCHAR(120),
  role VARCHAR(20) NOT NULL CHECK (role IN ('patient','caregiver')), password_hash VARCHAR(255) NOT NULL,
  patient_username VARCHAR(60), created_at TIMESTAMP DEFAULT now());
CREATE TABLE caregiver_invites (
  id SERIAL PRIMARY KEY, patient_id INT NOT NULL REFERENCES users(id), code_hash CHAR(64) UNIQUE NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT now(), expires_at TIMESTAMP NOT NULL, used_at TIMESTAMP);
CREATE INDEX ix_caregiver_invites_patient ON caregiver_invites(patient_id);
CREATE INDEX ix_caregiver_invites_expiry ON caregiver_invites(expires_at);
CREATE TABLE caregiver_links (
  id SERIAL PRIMARY KEY, patient_id INT NOT NULL REFERENCES users(id), caregiver_id INT NOT NULL REFERENCES users(id),
  created_at TIMESTAMP NOT NULL DEFAULT now(), UNIQUE (patient_id, caregiver_id));
CREATE TABLE login_events (
  id SERIAL PRIMARY KEY, username VARCHAR(60), role VARCHAR(20), success BOOLEAN NOT NULL,
  ip VARCHAR(64), user_agent VARCHAR(300), created_at TIMESTAMP DEFAULT now());
CREATE INDEX ix_login_user ON login_events(username); CREATE INDEX ix_login_time ON login_events(created_at);
CREATE TABLE profiles (user_id INT PRIMARY KEY REFERENCES users(id), full_name VARCHAR(120), age INT,
  home_address TEXT, emergency_name VARCHAR(120), emergency_phone VARCHAR(40), conditions TEXT, updated_at TIMESTAMP DEFAULT now());
CREATE TABLE medicines (id SERIAL PRIMARY KEY, user_id INT REFERENCES users(id), name VARCHAR(120), dose VARCHAR(120), time_of_day VARCHAR(5));
CREATE TABLE appointments (id SERIAL PRIMARY KEY, user_id INT REFERENCES users(id), doctor VARCHAR(120),
  specialization VARCHAR(80), visit_date VARCHAR(10), visit_time VARCHAR(5));
CREATE TABLE game_sessions (id SERIAL PRIMARY KEY, user_id INT REFERENCES users(id), game VARCHAR(30), played_at TIMESTAMP,
  accuracy REAL, reaction_ms INT, memory_span INT, level INT, duration_ms INT, note VARCHAR(120), UNIQUE (user_id, played_at, game));
CREATE TABLE locations (id SERIAL PRIMARY KEY, user_id INT REFERENCES users(id), lat DOUBLE PRECISION, lng DOUBLE PRECISION, recorded_at TIMESTAMP);
CREATE TABLE alerts (id SERIAL PRIMARY KEY, user_id INT REFERENCES users(id), kind VARCHAR(30), created_at TIMESTAMP, UNIQUE (user_id, kind, created_at));

-- Useful queries for the app creator
-- Who logged in, newest first:
SELECT username, role, success, ip, created_at FROM login_events ORDER BY created_at DESC LIMIT 100;
-- Logins per user:
SELECT username, COUNT(*) FILTER (WHERE success) AS ok, COUNT(*) FILTER (WHERE NOT success) AS failed, MAX(created_at) AS last_seen
FROM login_events GROUP BY username ORDER BY last_seen DESC;
-- Patients whose recent accuracy fell 20% below their own baseline:
WITH r AS (SELECT user_id, accuracy, ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY played_at) AS n,
  ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY played_at DESC) AS m FROM game_sessions WHERE game <> 'medicine')
SELECT user_id, AVG(accuracy) FILTER (WHERE n<=5) AS baseline, AVG(accuracy) FILTER (WHERE m<=3) AS recent
FROM r GROUP BY user_id HAVING COUNT(*)>=8 AND AVG(accuracy) FILTER (WHERE m<=3) < 0.8*AVG(accuracy) FILTER (WHERE n<=5);
