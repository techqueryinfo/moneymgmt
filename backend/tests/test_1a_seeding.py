def test_register_seeds_categories_and_self_member(client, db_session):
    from app.modules.categories.models import ExpenseCategory
    from app.modules.categories.service import DEFAULT_CATEGORIES
    from app.modules.family.models import FamilyMember
    from app.modules.workspaces.models import Workspace

    client.post(
        "/api/v1/auth/register",
        json={"email": "seed@example.com", "password": "secret123", "full_name": "Seed User"},
    )
    ws = db_session.query(Workspace).filter_by(type="personal").one()

    cats = db_session.query(ExpenseCategory).filter_by(workspace_id=ws.id).all()
    assert len(cats) == len(DEFAULT_CATEGORIES)
    assert all(c.is_default for c in cats)

    selves = db_session.query(FamilyMember).filter_by(workspace_id=ws.id, relation="self").all()
    assert len(selves) == 1
    assert selves[0].name == "Seed User"
    assert selves[0].user_id is not None
