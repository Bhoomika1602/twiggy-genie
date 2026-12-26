import asyncio
import re

import httpx

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models import User
from app.schemas.auth import UserProfileResponse, UserProfileUpdate


router = APIRouter(prefix="/api/profile", tags=["User Profile"])


@router.get("", response_model=UserProfileResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("", response_model=UserProfileResponse)
def update_profile(
    data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updates = data.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(status_code=400, detail="No profile fields provided")

    if "address" in updates:
        address = updates["address"]
        updates["address"] = address.strip() if address else None

        if "address_lat" not in updates and "address_lng" not in updates:
            updates["address_lat"] = None
            updates["address_lng"] = None

    if "city" in updates:
        new_city = (updates["city"] or "").strip()
        if new_city.lower() != (current_user.city or "").lower():
            updates["address_lat"] = None
            updates["address_lng"] = None
        updates["city"] = new_city

    if ("address_lat" in updates) != ("address_lng" in updates):
        raise HTTPException(
            status_code=400,
            detail="Latitude and longitude must be supplied together",
        )

    for field, value in updates.items():
        setattr(current_user, field, value)

    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/geocode-address", response_model=UserProfileResponse)
async def geocode_saved_address(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.address:
        raise HTTPException(status_code=400, detail="Please save a delivery address first")

    if not current_user.city:
        raise HTTPException(status_code=400, detail="Please select a city in your profile first")

    # Reuse already verified coordinates.
    if current_user.address_lat is not None and current_user.address_lng is not None:
        return current_user

    parts = [p.strip() for p in current_user.address.split(",") if p.strip()]
    queries = [f"{current_user.address}, India"]

    if len(parts) > 1:
        queries.append(f"{', '.join(parts[1:])}, {current_user.city}, India")

    url = "https://nominatim.openstreetmap.org/search"
    selected_city = current_user.city.lower().strip()
    pin_match = re.search(r"\b\d{6}\b", current_user.address)
    expected_pin = pin_match.group() if pin_match else None
    matched = None

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            for index, query in enumerate(queries):
                if index:
                    await asyncio.sleep(1.1)

                response = await client.get(
                    url,
                    params={
                        "q": query,
                        "format": "jsonv2",
                        "addressdetails": 1,
                        "limit": 5,
                        "countrycodes": "in",
                    },
                    headers={"User-Agent": "TwiggyGenie/1.0 (food ordering demo)"},
                )
                response.raise_for_status()
                candidates = response.json()

                for candidate in candidates:
                    details = candidate.get("address", {})
                    print("GEOCODE CANDIDATE:", candidate.get("display_name"), "| ADDRESS:", details)

                    if details.get("country_code", "").lower() != "in":
                        continue

                    # Reject a conflicting PIN. Missing PIN is not sufficient
                    # to verify an address when the user supplied one.
                    actual_pin = re.sub(r"\D", "", details.get("postcode", ""))
                    if expected_pin and actual_pin != expected_pin:
                        continue

                    # Accept common city representations and aliases.
                    location_values = [
                        details.get(key, "")
                        for key in (
                            "city", "town", "municipality",
                            "city_district", "county", "state_district"
                        )
                    ]
                    location_text = " ".join(location_values).lower()

                    aliases = {
                        "bengaluru": ("bengaluru", "bangalore"),
                        "bangalore": ("bengaluru", "bangalore"),
                        "delhi": ("delhi", "new delhi"),
                        "new delhi": ("delhi", "new delhi"),
                    }
                    accepted_names = aliases.get(selected_city, (selected_city,))

                    if not any(name in location_text for name in accepted_names):
                        continue

                    matched = candidate
                    break

                if matched:
                    break

    except httpx.HTTPError as exc:
        print("GEOCODING ERROR:", str(exc))
        raise HTTPException(
            status_code=502,
            detail="Address geocoding service is unavailable",
        )

    if not matched:
        raise HTTPException(
            status_code=422,
            detail="No verified match found. Check the address, city and PIN code.",
        )

    current_user.address_lat = float(matched["lat"])
    current_user.address_lng = float(matched["lon"])

    db.commit()
    db.refresh(current_user)
    return current_user
