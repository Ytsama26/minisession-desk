"""Travel estimates: entered road distance, reviewed by the photographer.

Free area: the CMM's 82 municipalities, checked 2026-11-24.
https://cmm.qc.ca/a-propos/territoires-et-municipalites/
No geocoder or routing API is called; addresses are never sent to a map service.
"""
import re
import unicodedata
from decimal import Decimal
from validation import ValidationError, text_field, optional_text

CMM_MUNICIPALITIES = (
    "Baie-d'Urfé", "Beaconsfield", "Beauharnois", "Beloeil", "Blainville",
    "Boisbriand", "Bois-des-Filion", "Boucherville", "Brossard", "Calixa-Lavallée",
    "Candiac", "Carignan", "Chambly", "Charlemagne", "Châteauguay", "Contrecoeur",
    "Côte-Saint-Luc", "Delson", "Deux-Montagnes", "Dollard-des-Ormeaux", "Dorval",
    "Hampstead", "Hudson", "Kirkland", "La Prairie", "L'Assomption", "Laval",
    "Léry", "Les Cèdres", "L'Île-Cadieux", "L'Île-Dorval", "L'Île-Perrot",
    "Longueuil", "Lorraine", "Mascouche", "McMasterville", "Mercier", "Mirabel",
    "Montréal", "Montréal-Est", "Montréal-Ouest", "Mont-Royal", "Mont-Saint-Hilaire",
    "Notre-Dame-de-l'Île-Perrot", "Oka", "Otterburn Park", "Pincourt", "Pointe-Calumet",
    "Pointe-Claire", "Pointe-des-Cascades", "Repentigny", "Richelieu", "Rosemère",
    "Saint-Amable", "Saint-Basile-le-Grand", "Saint-Bruno-de-Montarville", "Saint-Constant",
    "Sainte-Anne-de-Bellevue", "Sainte-Anne-des-Plaines", "Sainte-Catherine", "Sainte-Julie",
    "Sainte-Marthe-sur-le-Lac", "Sainte-Thérèse", "Saint-Eustache", "Saint-Isidore",
    "Saint-Jean-Baptiste", "Saint-Joseph-du-Lac", "Saint-Lambert", "Saint-Lazare",
    "Saint-Mathias-sur-Richelieu", "Saint-Mathieu", "Saint-Mathieu-de-Beloeil",
    "Saint-Philippe", "Saint-Sulpice", "Senneville", "Terrasse-Vaudreuil", "Terrebonne",
    "Varennes", "Vaudreuil-Dorion", "Vaudreuil-sur-le-Lac", "Verchères", "Westmount",
)


def city_key(value):
    value = unicodedata.normalize("NFD", value.lower().replace("œ", "oe"))
    return re.sub(r"[^a-z0-9]", "", value)


FREE_CITIES = {city_key(name): name for name in CMM_MUNICIPALITIES}


def distance_tenths(value):
    """One decimal place; integer tenths keep both browser/server math exact."""
    if not re.fullmatch(r"[0-9]{1,4}(?:\.[0-9])?", value.strip()):
        raise ValidationError("Enter the one-way road distance in km, with at most one decimal.")
    tenths = int(Decimal(value.strip()) * 10)
    if not 1 <= tenths <= 15000:
        raise ValidationError("Outside Greater Montréal, distance must be 0.1 to 1,500 km.")
    return tenths


def travel_quote(policy, form):
    """Recalculate from the saved policy; never trust submitted fees/totals/zone."""
    municipality = text_field(form, "municipality", "Municipality", 80)
    canonical = FREE_CITIES.get(city_key(municipality))
    in_free_area = canonical is not None
    tenths = 0 if in_free_area else distance_tenths(form.get("distance_km", ""))
    multiplier = 2 if policy["travel_basis"] == "round_trip" else 1
    billed = tenths * multiplier
    fee = (policy["travel_rate_cents"] * billed + 5) // 10  # nearest cent, half up
    return {"municipality": canonical or municipality, "in_free_area": in_free_area,
            "distance_tenths": tenths, "billable_tenths": billed,
            "travel_fee_cents": fee, "price_cents": policy["base_price_cents"] + fee}


def booking_details(event, form):
    """Snapshot terms so later event edits cannot change an existing booking."""
    details = {"comments": optional_text(form, "comments", "Additional information", 1000),
               "location_mode": event.get("location_mode", "fixed"),
               "session_location": event["location"], "base_price_cents": event["price_cents"],
               "price_cents": event["price_cents"], "travel_fee_cents": 0,
               "status": "confirmed", "quote_revision": 0}
    if details["location_mode"] == "client":
        details.update(
            session_location=text_field(form, "client_address", "Session address or venue", 240),
            travel_origin=event["travel_origin"], travel_rate_cents=event["travel_rate_cents"],
            travel_basis=event["travel_basis"], status="pending_review",
        )
        details.update(travel_quote(details, form))
        details["requested_municipality"] = details["municipality"]
        details["requested_distance_tenths"] = details["distance_tenths"]
        details["original_price_cents"] = details["price_cents"]
    return details
