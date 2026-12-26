
import json
from pathlib import Path

from app.database import get_session_factory
from app.models import Restaurant, Dish


DATA_DIR = (
    Path(__file__).resolve().parents[3]
    / "dataset"
    / "twiggy_genie_v1"
)


def import_dataset():
    restaurants_file = DATA_DIR / "restaurants.json"
    dishes_file = DATA_DIR / "dishes.json"

    restaurants = json.loads(
        restaurants_file.read_text(encoding="utf-8")
    )
    dishes = json.loads(
        dishes_file.read_text(encoding="utf-8")
    )

    SessionFactory = get_session_factory()

    with SessionFactory() as session:
        try:
            # Insert or update restaurants while preserving their IDs.
            for item in restaurants:
                session.merge(Restaurant(**item))

            session.flush()

            # Insert or update dishes while preserving their IDs.
            for item in dishes:
                session.merge(Dish(**item))

            session.commit()

            print(f"Successfully imported {len(restaurants)} restaurants.")
            print(f"Successfully imported {len(dishes)} dishes.")

        except Exception:
            session.rollback()
            raise


if __name__ == "__main__":
    import_dataset()
