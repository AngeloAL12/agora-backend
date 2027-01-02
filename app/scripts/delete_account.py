"""Elimina una cuenta a partir de una solicitud recibida por correo.

Uso, dentro del contenedor del backend:

    python -m app.scripts.delete_account alumno@itmexicali.edu.mx
"""

import argparse
import asyncio

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registra todos los modelos)
from app.core.database import SessionLocal
from app.models.auth.user import User
from app.services.account_deletion_service import delete_account


async def run(db: Session, email: str) -> int:
    users = (
        db.execute(select(User).where(func.lower(User.email) == email.strip().lower()))
        .scalars()
        .all()
    )
    if not users:
        print(f"No hay ninguna cuenta con el correo {email}")
        return 1

    for user in users:
        print(f"Cuenta {user.id}: {user.name} <{user.email}>")
    # Confirmación escrita: el borrado no se puede deshacer.
    if input("Escribe ELIMINAR para borrar: ").strip() != "ELIMINAR":
        print("Cancelado, no se borró nada")
        return 1

    for user in users:
        user_id = user.id
        await delete_account(db, user)
        print(f"Cuenta {user_id} eliminada")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Elimina una cuenta de Agora")
    parser.add_argument("email", help="correo de la cuenta a eliminar")
    args = parser.parse_args()
    with SessionLocal() as db:
        return asyncio.run(run(db, args.email))


if __name__ == "__main__":
    raise SystemExit(main())
