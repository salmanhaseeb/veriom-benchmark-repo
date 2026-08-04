"""Seed the local database with a demo tenant for manual testing.

Usage: `python -m scripts.seed` (run from apps/api, with DATABASE_URL set).
Safe to re-run: it skips creation if the demo user already exists.
"""

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.domain.enums import MembershipRole, ProjectStatus
from app.models import Membership, Organization, Project, User


def run() -> None:
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == "demo@veriom.test").one_or_none()
        if existing is not None:
            print("Seed data already present (demo@veriom.test exists); skipping.")
            return

        owner = User(
            email="demo@veriom.test",
            password_hash=hash_password("demo-password-123"),
            full_name="Demo Owner",
        )
        admin_user = User(
            email="admin@veriom.test",
            password_hash=hash_password("admin-password-123"),
            full_name="Demo System Admin",
            is_system_admin=True,
        )
        db.add_all([owner, admin_user])
        db.flush()

        organization = Organization(name="Demo Organization", slug="demo-organization")
        db.add(organization)
        db.flush()

        db.add(Membership(user_id=owner.id, organization_id=organization.id, role=MembershipRole.OWNER))

        project = Project(
            organization_id=organization.id,
            name="Sample Project",
            description="A sample project created by the seed script.",
            status=ProjectStatus.ACTIVE,
        )
        db.add(project)
        db.commit()

        print("Seed data created:")
        print("  Organization owner: demo@veriom.test / demo-password-123")
        print("  System admin:       admin@veriom.test / admin-password-123")
        print(f"  Organization:       {organization.name} ({organization.slug})")
        print(f"  Project:            {project.name}")
    finally:
        db.close()


if __name__ == "__main__":
    run()
