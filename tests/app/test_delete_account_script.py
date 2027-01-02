import asyncio

from app.core.roles import RoleName
from app.models.auth.role import Role
from app.models.auth.user import User
from app.scripts.delete_account import run


def _seed_user(db) -> User:
    role = Role(name=RoleName.USER.value)
    db.add(role)
    db.flush()
    user = User(
        email="alumno@itmexicali.edu.mx",
        oauth_provider="test",
        oauth_sub="alumno",
        name="Alumno",
        id_role=role.id,
    )
    db.add(user)
    db.commit()
    return user


def test_script_deletes_account_after_confirmation(db, monkeypatch):
    user = _seed_user(db)
    monkeypatch.setattr("builtins.input", lambda _: "ELIMINAR")

    code = asyncio.run(run(db, "  ALUMNO@itmexicali.edu.mx "))

    db.refresh(user)
    assert code == 0
    assert user.name == "Cuenta eliminada"
    assert user.is_active is False


def test_script_keeps_account_without_confirmation(db, monkeypatch):
    user = _seed_user(db)
    monkeypatch.setattr("builtins.input", lambda _: "no")

    code = asyncio.run(run(db, user.email))

    db.refresh(user)
    assert code == 1
    assert user.name == "Alumno"


def test_script_reports_unknown_email(db):
    assert asyncio.run(run(db, "nadie@itmexicali.edu.mx")) == 1
