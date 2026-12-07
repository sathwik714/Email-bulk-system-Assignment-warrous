"""Small demo: personalised bulk email with parallel workers (PostgreSQL + psycopg)."""
import os
import threading

import psycopg

DSN = os.environ.get("DATABASE_URL", "postgresql://postgres@localhost:5432/emails")
CAMPAIGN = 1


def setup(conn):
    conn.execute(open("schema.sql").read())
    conn.execute("""INSERT INTO customers (name, gender, region, email)
        SELECT 'Customer ' || g, (ARRAY['F','M'])[1 + g % 2],
               (ARRAY['South','North','East'])[1 + g % 3], 'user' || g || '@example.com'
        FROM generate_series(1, 1000) g""")
    conn.execute("""INSERT INTO templates (campaign_id, region, gender, subject, body) VALUES
        (1, 'South', 'F', 'Hi {name}', 'South women offer'),
        (1, 'South', 'ALL', 'Hi {name}', 'South offer'),
        (1, 'ALL', 'F', 'Hi {name}', 'Offer for women'),
        (1, 'ALL', 'ALL', 'Hi {name}', 'Default offer')""")
    conn.commit()


def create_jobs(conn):
    """Step 1: one job per customer, with the best template (fallback order)."""
    conn.execute("""
        INSERT INTO email_jobs (campaign_id, customer_id, template_id)
        SELECT 1, c.customer_id,
          (SELECT t.template_id FROM templates t
           WHERE t.campaign_id = 1
             AND t.region IN (c.region, 'ALL') AND t.gender IN (c.gender, 'ALL')
           ORDER BY (t.region = c.region) DESC, (t.gender = c.gender) DESC
           LIMIT 1)
        FROM customers c
        ON CONFLICT DO NOTHING""")
    conn.commit()


def worker(name, sent_log):
    """Step 2: claim a batch, commit, then send. SKIP LOCKED = never wait for other workers."""
    conn = psycopg.connect(DSN, client_encoding="UTF8")
    while True:
        jobs = conn.execute("""
            WITH picked AS (
              SELECT customer_id FROM email_jobs
              WHERE campaign_id = 1 AND status = 'PENDING'
              ORDER BY customer_id LIMIT 50
              FOR UPDATE SKIP LOCKED)
            UPDATE email_jobs j SET status = 'SENDING' FROM picked p
            WHERE j.campaign_id = 1 AND j.customer_id = p.customer_id
            RETURNING j.customer_id, j.template_id""").fetchall()
        conn.commit()                      # locks released before sending
        if not jobs:
            return
        for customer_id, template_id in jobs:
            name_, email = conn.execute(
                "SELECT name, email FROM customers WHERE customer_id = %s", (customer_id,)).fetchone()
            subject, body = conn.execute(
                "SELECT subject, body FROM templates WHERE template_id = %s", (template_id,)).fetchone()
            sent_log.append((email, subject.replace("{name}", name_), body))  # pretend to send
            conn.execute("UPDATE email_jobs SET status = 'SENT' WHERE campaign_id = 1 "
                         "AND customer_id = %s", (customer_id,))
        conn.commit()


if __name__ == "__main__":
    conn = psycopg.connect(DSN, client_encoding="UTF8")
    setup(conn)
    create_jobs(conn)
    log = []
    threads = [threading.Thread(target=worker, args=(f"w{i}", log)) for i in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    print("emails sent:", len(log), "| unique recipients:", len({e for e, *_ in log}))
    print(conn.execute("SELECT status, count(*) FROM email_jobs GROUP BY status").fetchall())
    print("template used per group:")
    for row in conn.execute("""SELECT c.region, c.gender, t.region, t.gender, count(*)
        FROM email_jobs j JOIN customers c USING (customer_id) JOIN templates t USING (template_id)
        GROUP BY 1,2,3,4 ORDER BY 1,2"""):
        print("  customer", row[:2], "-> template", row[2:4], "x", row[4])
    print("sample:", log[0])
