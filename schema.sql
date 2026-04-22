-- ============================================
-- CLUB MANAGEMENT SYSTEM — MySQL Schema v2
-- Run: mysql -u root -p < schema.sql
-- ============================================

CREATE DATABASE IF NOT EXISTS club_management;
USE club_management;

DROP TABLE IF EXISTS event_registrations;
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS clubs;
DROP TABLE IF EXISTS users;

-- USERS
CREATE TABLE users (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  name         VARCHAR(100)  NOT NULL,
  email        VARCHAR(100)  NOT NULL UNIQUE,
  password     VARCHAR(255)  NOT NULL,
  role         ENUM('admin','student') NOT NULL DEFAULT 'student',
  department   VARCHAR(100)  DEFAULT '',
  college      VARCHAR(150)  DEFAULT '',
  phone        VARCHAR(20)   DEFAULT '',
  created_at   TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- CLUBS
CREATE TABLE clubs (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  name         VARCHAR(100)  NOT NULL,
  description  TEXT          DEFAULT '',
  category     VARCHAR(60)   DEFAULT 'General',
  logo_color   VARCHAR(20)   DEFAULT '#6366f1',
  member_count INT           DEFAULT 0,
  created_at   TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- EVENTS
CREATE TABLE events (
  id               INT AUTO_INCREMENT PRIMARY KEY,
  title            VARCHAR(150)  NOT NULL,
  description      TEXT          DEFAULT '',
  club_id          INT           DEFAULT NULL,
  event_date       DATE          NOT NULL,
  venue            VARCHAR(200)  DEFAULT '',
  max_participants INT           DEFAULT 100,
  fee              DECIMAL(10,2) DEFAULT 0.00,
  status           ENUM('upcoming','ongoing','completed') DEFAULT 'upcoming',
  created_at       TIMESTAMP     DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (club_id) REFERENCES clubs(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- EVENT REGISTRATIONS
CREATE TABLE event_registrations (
  id             INT AUTO_INCREMENT PRIMARY KEY,
  user_id        INT          NOT NULL,
  event_id       INT          NOT NULL,
  payment_status ENUM('pending','paid') DEFAULT 'paid',
  transaction_id VARCHAR(50)  NOT NULL,
  registered_at  TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_reg (user_id, event_id),
  FOREIGN KEY (user_id)  REFERENCES users(id)  ON DELETE CASCADE,
  FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
) ENGINE=InnoDB;