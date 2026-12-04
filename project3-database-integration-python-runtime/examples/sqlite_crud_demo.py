import tempfile
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import models  # noqa: F401  (registers tables on Base.metadata)
from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "crud_demo.db"
        engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(bind=engine)
        print(f"Using temporary database: {db_path} (netpulse.db is not touched)\n")

        with Session(engine) as session:
            session.add(DeviceRow(device_id="DEMO-1", name="Demo Router", device_type="router",
                                  ip_address="10.0.0.1", status="online"))
            session.commit()
            print("CREATE: session.add() + commit() inserted DEMO-1")

        with Session(engine) as session:
            row = session.scalars(select(DeviceRow).where(DeviceRow.device_id == "DEMO-1")).one()
            print(f"READ:   select() found {row.device_id} '{row.name}' status={row.status}")

        with Session(engine) as session:
            row = session.scalars(select(DeviceRow).where(DeviceRow.device_id == "DEMO-1")).one()
            row.status = "offline"
            session.commit()
            print(f"UPDATE: changed attribute and committed -> status={row.status}")

        with Session(engine) as session:
            row = session.scalars(select(DeviceRow).where(DeviceRow.device_id == "DEMO-1")).one()
            session.delete(row)
            session.commit()
            remaining = session.scalars(select(DeviceRow)).all()
            print(f"DELETE: session.delete() + commit() removed DEMO-1 -> {len(remaining)} rows left")

        engine.dispose()


if __name__ == "__main__":
    main()
