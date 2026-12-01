"""Travel prices from a server-verified route, reviewed by the photographer.

Free area: the CMM's 82 municipalities, checked 2026-11-24.
https://cmm.qc.ca/a-propos/territoires-et-municipalites/
The routing module supplies the resolved municipality and driving distance.
"""
import re
import unicodedata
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


def travel_quote(policy, resolved):
    """The resolved trip is server data, never request.form or browser amounts."""
    in_free_area = resolved["in_free_area"]
    tenths = resolved["distance_tenths"]
    multiplier = 2 if policy["travel_basis"] == "round_trip" else 1
    billed = 0 if in_free_area else tenths * multiplier
    fee = (policy["travel_rate_cents"] * billed + 5) // 10  # nearest cent, half up
    return {**resolved, "billable_tenths": billed, "base_price_cents": policy["base_price_cents"],
            "travel_fee_cents": fee, "price_cents": policy["base_price_cents"] + fee}


def booking_details(event, form, verified_quote=None):
    """Snapshot terms so later event edits cannot change an existing booking."""
    details = {"comments": optional_text(form, "comments", "Additional information", 1000),
               "location_mode": event.get("location_mode", "fixed"),
               "session_location": event["location"], "base_price_cents": event["price_cents"],
               "price_cents": event["price_cents"], "travel_fee_cents": 0,
               "status": "confirmed", "quote_revision": 0}
    if details["location_mode"] == "client":
        if verified_quote is None:
            raise ValidationError("Calculate travel from your address before requesting the session.")
        details.update(
            session_location=text_field(form, "client_address", "Session address or venue", 240),
            travel_origin=event["travel_origin"], travel_rate_cents=event["travel_rate_cents"],
            travel_basis=event["travel_basis"], status="pending_review",
        )
        details.update(verified_quote)
        details["requested_location"] = details["session_location"]
        details["requested_municipality"] = details["municipality"]
        details["requested_distance_tenths"] = details["distance_tenths"]
        details["original_price_cents"] = details["price_cents"]
    return details
