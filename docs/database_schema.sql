-- BrainQuest AI: PLANNED PostgreSQL schema (Phase 4).
-- NOT wired into the app yet. Today the app stores progress in the browser and the
-- backend only keeps a small SQLite leaderboard. Use this as the starting migration.

CREATE TABLE students (
  id            BIGSERIAL PRIMARY KEY,
  username      VARCHAR(20) UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,              -- bcrypt or argon2, never plain text
  role          VARCHAR(10) NOT NULL DEFAULT 'student' CHECK (role IN ('student','teacher','admin')),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE profiles (
  student_id   BIGINT PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
  display_name VARCHAR(20) NOT NULL,        -- nickname only, shown on leaderboards
  path         VARCHAR(10) NOT NULL CHECK (path IN ('school','college')),
  grade        VARCHAR(20),
  avatar       VARCHAR(8)
);
CREATE TABLE learning_paths (id SERIAL PRIMARY KEY, name VARCHAR(40) UNIQUE NOT NULL);
CREATE TABLE subjects (id SERIAL PRIMARY KEY, path_id INT REFERENCES learning_paths(id), name VARCHAR(60) NOT NULL);
CREATE TABLE topics   (id SERIAL PRIMARY KEY, subject_id INT REFERENCES subjects(id), name VARCHAR(80) NOT NULL);
CREATE TABLE questions (
  id          BIGSERIAL PRIMARY KEY,
  topic_id    INT REFERENCES topics(id),
  difficulty  VARCHAR(12) NOT NULL CHECK (difficulty IN ('beginner','intermediate','advanced')),
  body        TEXT NOT NULL,
  options     JSONB NOT NULL,
  answer      SMALLINT NOT NULL,
  hint        TEXT,
  explanation TEXT NOT NULL,
  verified    BOOLEAN NOT NULL DEFAULT false,  -- true only after a teacher has checked it
  reported    INT NOT NULL DEFAULT 0
);
CREATE TABLE missions (
  id SERIAL PRIMARY KEY, subject_id INT REFERENCES subjects(id),
  title VARCHAR(80) NOT NULL, story TEXT, objective TEXT, level VARCHAR(12)
);
CREATE TABLE mission_attempts (
  id BIGSERIAL PRIMARY KEY, student_id BIGINT REFERENCES students(id) ON DELETE CASCADE,
  mission_id INT REFERENCES missions(id), score INT NOT NULL, total INT NOT NULL,
  xp_awarded INT NOT NULL, seconds INT, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE quiz_results (
  id BIGSERIAL PRIMARY KEY, student_id BIGINT REFERENCES students(id) ON DELETE CASCADE,
  subject_id INT REFERENCES subjects(id), score INT NOT NULL, total INT NOT NULL,
  seconds INT, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE xp_transactions (
  id BIGSERIAL PRIMARY KEY, student_id BIGINT REFERENCES students(id) ON DELETE CASCADE,
  amount INT NOT NULL, reason VARCHAR(80) NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE achievements (
  student_id BIGINT REFERENCES students(id) ON DELETE CASCADE,
  code VARCHAR(40) NOT NULL, earned_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (student_id, code)
);
CREATE TABLE study_plans (
  id BIGSERIAL PRIMARY KEY, student_id BIGINT REFERENCES students(id) ON DELETE CASCADE,
  task TEXT NOT NULL, subject VARCHAR(60), due DATE, done BOOLEAN NOT NULL DEFAULT false
);
CREATE TABLE learning_progress (
  student_id BIGINT REFERENCES students(id) ON DELETE CASCADE,
  topic_id INT REFERENCES topics(id), attempted INT NOT NULL DEFAULT 0, correct INT NOT NULL DEFAULT 0,
  PRIMARY KEY (student_id, topic_id)
);
CREATE INDEX idx_xp_student ON xp_transactions(student_id, created_at);
