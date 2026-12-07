DROP TABLE IF EXISTS email_jobs, templates, customers CASCADE;

CREATE TABLE customers (
  customer_id SERIAL PRIMARY KEY,
  name TEXT NOT NULL, gender TEXT NOT NULL, region TEXT NOT NULL, email TEXT NOT NULL
);

-- 'ALL' means "any value"; ALL/ALL is the default template
CREATE TABLE templates (
  template_id SERIAL PRIMARY KEY,
  campaign_id INT NOT NULL,
  region TEXT NOT NULL DEFAULT 'ALL',
  gender TEXT NOT NULL DEFAULT 'ALL',
  subject TEXT NOT NULL, body TEXT NOT NULL,
  UNIQUE (campaign_id, region, gender)
);

-- one job = one email to one customer in one campaign
CREATE TABLE email_jobs (
  campaign_id INT NOT NULL,
  customer_id INT NOT NULL REFERENCES customers,
  template_id INT NOT NULL REFERENCES templates,
  status TEXT NOT NULL DEFAULT 'PENDING',   -- PENDING, SENDING, SENT
  PRIMARY KEY (campaign_id, customer_id)
);
CREATE INDEX ix_pending ON email_jobs (campaign_id, customer_id) WHERE status = 'PENDING';
