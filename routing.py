"""Address lookup through Photon; driving distance through FOSSGIS OSRM.

Public endpoints allow light usage. Cache requests and limit each provider to
one request/second. Endpoints can be changed through server environment settings.
Never replace a failed lookup with a straight-line distance or a zero travel fee.
"""
import copy
import json
import math
import os
import re
import time
from collections import OrderedDict
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from travel import FREE_CITIES, city_key
from validation import ValidationError


class MappingUnavailable(ValidationError):
    pass


def point_distance(a, b):
    """Metres between geocoder candidates, used only to detect ambiguous results."""
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    value = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 12742000 * math.asin(min(1, math.sqrt(value)))


class MappingClient:
    def __init__(self):
        self.photon_url = os.environ.get("PHOTON_URL", "https://photon.komoot.io/api/")
        self.osrm_url = os.environ.get("OSRM_URL", "https://routing.openstreetmap.de/routed-car/route/v1/driving")
        self._lock = Lock()
        self._last_request = {}
        self._cache = OrderedDict()

    def _fetch(self, provider, url):
        with self._lock:
            now = time.monotonic()
            cached = self._cache.get(url)
            if cached and now - cached[0] < 900:
                self._cache.move_to_end(url)
                return copy.deepcopy(cached[1])
            delay = 1.05 - (now - self._last_request.get(provider, 0))
            if delay > 0:
                time.sleep(delay)
            self._last_request[provider] = time.monotonic()
            req = Request(url, headers={"User-Agent": "MiniSessionDesk/1.1 (photography booking)",
                                        "Accept": "application/json"})
            try:
                with urlopen(req, timeout=8) as response:
                    raw = response.read(512001)
                if len(raw) > 512000:
                    raise ValueError("Oversized map response")
                result = json.loads(raw)
                if not isinstance(result, dict):
                    raise ValueError("Invalid map response")
            except (HTTPError, URLError, TimeoutError, OSError, ValueError):
                raise MappingUnavailable("Address and route lookup is temporarily unavailable. Try Calculate travel again shortly.") from None
            self._cache[url] = (time.monotonic(), result)
            while len(self._cache) > 256:
                self._cache.popitem(last=False)
            return copy.deepcopy(result)

    def geocode(self, address, *, origin=False):
        query = address.strip()
        if len(query) < 8:
            raise ValidationError("Enter a complete street address, including municipality and postal code.")
        params = {"q": query, "countrycode": "CA", "limit": 8, "lang": "fr",
                  "lat": 45.5017, "lon": -73.5673}
        result = self._fetch("photon", self.photon_url + "?" + urlencode(params))
        number = re.match(r"\s*([0-9]+[A-Za-z]?(?:-[0-9]+)?)\b", query)
        requested_number = number.group(1).lower() if number else None
        requested_postcode = re.search(r"\b([A-Za-z][0-9][A-Za-z])\s*([0-9][A-Za-z][0-9])\b", query)
        candidates = []
        features = result.get("features")
        if not isinstance(features, list):
            raise MappingUnavailable("The address service returned an invalid response. Try again shortly.")
        for feature in features:
            try:
                props = feature["properties"]
                coords = feature["geometry"]["coordinates"]
                if feature["geometry"]["type"] != "Point" or len(coords) != 2:
                    continue
                if not all(type(n) in (int, float) and math.isfinite(n) for n in coords):
                    continue
                if not (-180 <= coords[0] <= 180 and -90 <= coords[1] <= 90):
                    continue
                if props.get("countrycode", "").upper() != "CA":
                    continue
                city = props.get("city", "").strip()
                if not city or props.get("type") in ("city", "district", "state", "county", "country", "locality", "street"):
                    continue
                if requested_number and str(props.get("housenumber", "")).lower() != requested_number:
                    continue
                if requested_postcode:
                    postcode = "".join(requested_postcode.groups()).upper()
                    if re.sub(r"\s", "", props.get("postcode", "")).upper() != postcode:
                        continue
                if not props.get("street") and not props.get("name"):
                    continue
                street = " ".join(str(props.get(key, "")) for key in ("housenumber", "street")).strip()
                label = ", ".join(part for part in (street or props.get("name"), city,
                                  props.get("state"), props.get("postcode"), "Canada") if part)
                free = city_key(props.get("state", "")) in ("quebec", "qc") and city_key(city) in FREE_CITIES
                candidates.append({"coordinates": coords, "label": label, "municipality": city,
                                   "in_free_area": free})
            except (KeyError, TypeError, AttributeError):
                continue
        if not candidates:
            who = "photographer's starting address" if origin else "session address"
            raise ValidationError(f"Could not locate the exact {who}. Include the street number, municipality and postal code; check the spelling.")
        first = candidates[0]
        if any(point_distance(first["coordinates"], other["coordinates"]) > 200 for other in candidates[1:]):
            raise ValidationError("This address matches more than one place. Add the correct municipality and postal code.")
        if origin and not first["in_free_area"]:
            raise ValidationError("The photographer's starting address must resolve to a Greater Montréal municipality. Ask the photographer to check it.")
        return first

    def driving_metres(self, origin, destination):
        # Coincident coordinates are the same point; all other distances use roads.
        if origin["coordinates"] == destination["coordinates"]:
            return 0
        coordinates = ";".join(",".join(f"{n:.7f}" for n in item["coordinates"])
                               for item in (origin, destination))
        result = self._fetch("osrm", self.osrm_url.rstrip("/") + "/" + coordinates
                             + "?overview=false&steps=false&alternatives=false&radiuses=250;250")
        try:
            if result.get("code") != "Ok" or not isinstance(result.get("routes"), list) or not result["routes"]:
                raise ValueError()
            metres = result["routes"][0]["distance"]
            if isinstance(metres, bool) or not isinstance(metres, (int, float)) or not math.isfinite(metres) or not 0 <= metres <= 1500000:
                raise ValueError()
            waypoints = result.get("waypoints", [])
            if not isinstance(waypoints, list) or len(waypoints) != 2 or any(
                not isinstance(w, dict) or type(w.get("distance")) not in (int, float)
                or not math.isfinite(w["distance"]) or not 0 <= w["distance"] <= 250
                for w in waypoints
            ):
                raise ValueError()
            return metres
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            raise ValidationError("No reliable driving route was found between these addresses. Check both addresses or contact the photographer.") from None

    def resolve_trip(self, origin_address, destination_address):
        origin = self.geocode(origin_address, origin=True)
        destination = self.geocode(destination_address)
        metres = self.driving_metres(origin, destination)
        return {"municipality": destination["municipality"],
                "in_free_area": destination["in_free_area"],
                "distance_tenths": int(math.floor(metres / 100 + .5)),
                "resolved_address": destination["label"], "resolved_origin": origin["label"],
                "distance_source": "OSRM / OpenStreetMap"}
