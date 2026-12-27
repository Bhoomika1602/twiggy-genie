
import json
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

from app.database import get_session_factory
from app.models import Restaurant, Dish


DATA_DIR = (
    Path(__file__).resolve().parents[3]
    / "dataset"
    / "twiggy_genie_v1"
)

BATCH_SIZE = 100


def import_records(session, model, records, label):
    table = model.__table__
    primary_keys = list(table.primary_key.columns)

    if not primary_keys:
        raise ValueError(f"{label} has no primary key")

    total = len(records)
    print(f"\nImporting {label}: {total} records...", flush=True)

    for start in range(0, total, BATCH_SIZE):
        batch = records[start:start + BATCH_SIZE]

        # Keep only columns belonging to this database table.
        valid_columns = set(table.columns.keys())
        batch = [
            {key: value for key, value in item.items()
             if key in valid_columns}
            for item in batch
        ]

        statement = insert(table).values(batch)

        # Insert new records or update existing records by primary key.
        update_columns = {
            column.name: getattr(statement.excluded, column.name)
            for column in table.columns
            if column not in primary_keys
        }

        statement = statement.on_conflict_do_update(
            index_elements=primary_keys,
            set_=update_columns,
        )

        session.execute(statement)

        processed = min(start + len(batch), total)
        print(f"{label}: {processed}/{total}", flush=True)

    print(f"{label} batch processing complete.", flush=True)


def import_dataset():
    print("Loading dataset...", flush=True)

    restaurants_file = DATA_DIR / "restaurants.json"
    dishes_file = DATA_DIR / "dishes.json"

    restaurants = json.loads(
        restaurants_file.read_text(encoding="utf-8")
    )
    dishes = json.loads(
        dishes_file.read_text(encoding="utf-8")
    )

    print(f"Loaded {len(restaurants)} restaurants.", flush=True)
    print(f"Loaded {len(dishes)} dishes.", flush=True)

    print("\nConnecting to database...", flush=True)
    SessionFactory = get_session_factory()

    with SessionFactory() as session:
        try:
            import_records(
                session, Restaurant, restaurants, "Restaurants"
            )

            import_records(
                session, Dish, dishes, "Dishes"
            )

            print("\nCommitting transaction...", flush=True)
            session.commit()

            print("\nIMPORT COMPLETED SUCCESSFULLY!", flush=True)
            print(f"Restaurants: {len(restaurants)}", flush=True)
            print(f"Dishes: {len(dishes)}", flush=True)

        except Exception:
            session.rollback()
            print("\nIMPORT FAILED. Transaction rolled back.", flush=True)
            raise


if __name__ == "__main__":
    import_dataset()
