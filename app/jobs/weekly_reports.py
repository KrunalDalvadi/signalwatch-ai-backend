# app/jobs/weekly_reports.py

from app.database.session import get_session
from app.database.models.organization import Organization
from app.services.report_engine import generate_weekly_report


async def run_weekly_reports():
    print("Weekly report job triggered")

    db = get_session()

    try:
        orgs = db.query(Organization).all()

        if not orgs:
            print("No organizations found")
            return

        for org in orgs:
            print(f"Generating weekly report for org {org.id}")

            try:
                report = generate_weekly_report(db, org.id)

                if report:
                    print(f"Report created: ID {report.id}")
                else:
                    print("No insights found for this org")

            except Exception as e:
                print(f"Error generating report for org {org.id}: {e}")

    except Exception as e:
        print("Weekly report job crashed:", e)

    finally:
        db.close()
