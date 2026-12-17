"""Create the tables and load fictional employees. Safe to run more than once."""
from .connection import get_connection, initialize_database

# id, name, department, designation, casual, sick, earned
PEOPLE = [
    ("E101", "Asha Rao",       "Engineering", "Software Engineer",        8, 7, 12),
    ("E102", "Vikram Shah",    "Engineering", "Senior Data Scientist",    5, 4, 10),
    ("E103", "Meera Singh",    "HR",          "HR Manager",              10, 9, 15),
    ("E104", "Rahul Verma",    "IT Support",  "System Administrator",     6, 8, 11),
    ("E105", "Priya Nair",     "Finance",     "Financial Analyst",        3, 6,  9),
    ("E106", "Arjun Reddy",    "Engineering", "ML Engineer",             11, 10, 14),
    ("E107", "Sneha Iyer",     "Marketing",   "Content Strategist",       7, 5,  8),
    ("E108", "Karan Malhotra", "Sales",       "Account Executive",        2, 9,  6),
    ("E109", "Divya Menon",    "Engineering", "QA Engineer",              9, 3, 13),
    ("E110", "Rohan Das",      "Operations",  "Operations Lead",          4, 7, 15),
    ("E111", "Ananya Gupta",   "Design",      "UX Designer",             12, 10, 7),
    ("E112", "Suresh Kumar",   "Finance",     "Accounts Manager",         1, 2,  5),
    ("E113", "Neha Joshi",     "HR",          "Talent Acquisition Lead",  6, 6, 10),
    ("E114", "Imran Khan",     "IT Support",  "Network Engineer",         8, 4, 12),
    ("E115", "Lakshmi Pillai", "Sales",       "Sales Manager",           10, 8,  4),
]
TICKETS = [
    ("E102", "IT", "VPN disconnects every few minutes", "in_progress"),
    ("E102", "HR", "Need an employment verification letter", "resolved"),
    ("E105", "IT", "Laptop battery drains in one hour", "open"),
    ("E108", "HR", "Incorrect amount on November payslip", "open"),
]


def seed() -> None:
    initialize_database()
    with get_connection() as connection, connection.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO hr.employees VALUES (%s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
            [(i, n, d, t, n.lower().replace(" ", ".") + "@acme.example") for i, n, d, t, *_ in PEOPLE])
        cursor.executemany(
            "INSERT INTO hr.leave_balances VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING",
            [(p[0], *p[4:]) for p in PEOPLE])
        cursor.execute("SELECT count(*) FROM hr.support_tickets")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO hr.support_tickets (employee_id, category, description, status) "
                "VALUES (%s, %s, %s, %s)", TICKETS)
    print(f"Database ready: {len(PEOPLE)} fictional employees.")


if __name__ == "__main__":
    seed()
