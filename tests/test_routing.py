"""Provider response contracts; no external requests in automated tests."""
import copy
import json
from urllib.error import URLError

import pytest
from routing import MappingClient, MappingUnavailable
from validation import ValidationError


def feature(city="Montréal", coords=None, **changes):
    props = {"countrycode": "CA", "city": city, "state": "Québec", "type": "house",
             "housenumber": "275", "street": "Rue Notre-Dame Est", "postcode": "H2Y 1G8"}
    props.update(changes)
    return {"properties": props, "geometry": {"type": "Point", "coordinates": coords or [-73.554142, 45.5088382]}}


def test_address_resolution_uses_provider_city_and_rejects_non_local_origin(monkeypatch):
    maps = MappingClient()
    monkeypatch.setattr(maps, "_fetch", lambda *_: {"features": [feature()]})
    resolved = maps.geocode("275 Rue Notre-Dame Est, Montréal")
    assert resolved["in_free_area"] and resolved["municipality"] == "Montréal"
    monkeypatch.setattr(maps, "_fetch", lambda *_: {"features": [feature(city="Trois-Rivières")]})
    assert not maps.geocode("275 Example Street, Trois-Rivières")["in_free_area"]
    with pytest.raises(ValidationError):
        maps.geocode("275 Example Street, Trois-Rivières", origin=True)


@pytest.mark.parametrize("props", [{"type": "city"}, {"housenumber": "276"},
    {"countrycode": "US"}, {"city": ""}, {"postcode": "H3A 1A1"}])
def test_imprecise_or_mismatched_addresses_are_rejected(monkeypatch, props):
    maps = MappingClient()
    monkeypatch.setattr(maps, "_fetch", lambda *_: {"features": [feature(**props)]})
    with pytest.raises(ValidationError):
        maps.geocode("275 Rue Notre-Dame Est, Montréal, H2Y 1G8")


def test_far_apart_matching_addresses_are_ambiguous(monkeypatch):
    maps = MappingClient()
    monkeypatch.setattr(maps, "_fetch", lambda *_: {"features": [feature(), feature(coords=[-72.54, 46.34])]})
    with pytest.raises(ValidationError, match="more than one"):
        maps.geocode("275 Rue Notre-Dame Est, Montréal")


def test_nearby_duplicate_map_objects_are_accepted(monkeypatch):
    maps = MappingClient()
    monkeypatch.setattr(maps, "_fetch", lambda *_: {"features": [feature(), feature(coords=[-73.55415, 45.50883])]})
    assert maps.geocode("275 Rue Notre-Dame Est, Montréal")["in_free_area"]


def test_real_road_distance_is_used_and_rounded(monkeypatch):
    maps = MappingClient()
    origin = {"coordinates": [-73.55, 45.5], "label": "Montréal", "in_free_area": True, "municipality": "Montréal"}
    dest = {"coordinates": [-72.54, 46.34], "label": "Trois-Rivières", "in_free_area": False, "municipality": "Trois-Rivières"}
    monkeypatch.setattr(maps, "geocode", lambda address, **kw: origin if kw.get("origin") else dest)
    urls = []
    def response(provider, url):
        urls.append(url)
        return {"code": "Ok", "routes": [{"distance": 138549.9}], "waypoints": [{"distance": 10}, {"distance": 20}]}
    monkeypatch.setattr(maps, "_fetch", response)
    trip = maps.resolve_trip("starting point", "destination")
    assert trip["distance_tenths"] == 1385 and not trip["in_free_area"]
    assert "routed-car/route/v1/driving" in urls[0]
    assert "radiuses=250;250" in urls[0]


@pytest.mark.parametrize("distance", [-1, float("nan"), float("inf"), "120", True, 1500001])
def test_invalid_provider_distance_is_not_used(monkeypatch, distance):
    maps = MappingClient()
    monkeypatch.setattr(maps, "_fetch", lambda *_: {"code": "Ok", "routes": [{"distance": distance}],
                                                  "waypoints": [{"distance": 0}, {"distance": 0}]})
    with pytest.raises(ValidationError):
        maps.driving_metres({"coordinates": [-73, 45]}, {"coordinates": [-72, 46]})


def test_no_route_and_distant_road_snapping_fail(monkeypatch):
    maps = MappingClient()
    for payload in [{"code": "NoRoute", "routes": []},
                    {"code": "Ok", "routes": [{"distance": 120000}], "waypoints": [{"distance": 1000}, {"distance": 0}]}]:
        monkeypatch.setattr(maps, "_fetch", lambda *_, p=payload: p)
        with pytest.raises(ValidationError):
            maps.driving_metres({"coordinates": [-73, 45]}, {"coordinates": [-72, 46]})


def test_provider_failure_is_explicit(monkeypatch):
    def unavailable(*args, **kwargs):
        raise URLError("test offline")
    monkeypatch.setattr("routing.urlopen", unavailable)
    with pytest.raises(MappingUnavailable):
        MappingClient()._fetch("photon", "https://example.test")


def test_provider_cache_avoids_repeated_requests(monkeypatch):
    calls = []
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self, amount): return json.dumps({"features": []}).encode()
    monkeypatch.setattr("routing.urlopen", lambda *a, **k: calls.append(a) or Response())
    maps = MappingClient()
    first = maps._fetch("photon", "https://example.test/address")
    first["features"].append("changed outside cache")
    second = maps._fetch("photon", "https://example.test/address")
    assert second["features"] == [] and len(calls) == 1


@pytest.mark.parametrize("features", [None, {}, "invalid"])
def test_malformed_geocoder_container_has_graceful_error(monkeypatch, features):
    maps = MappingClient()
    monkeypatch.setattr(maps, "_fetch", lambda *_: {"features": features})
    with pytest.raises(MappingUnavailable):
        maps.geocode("275 Rue Notre-Dame Est, Montréal")


@pytest.mark.parametrize("changes", [{"routes": [None]}, {"routes": {}},
    {"waypoints": [None, None]}, {"waypoints": None},
    {"waypoints": [{"distance": True}, {"distance": 0}]}])
def test_malformed_route_containers_have_graceful_error(monkeypatch, changes):
    maps = MappingClient()
    payload = {"code": "Ok", "routes": [{"distance": 120000}],
               "waypoints": [{"distance": 0}, {"distance": 0}], **changes}
    monkeypatch.setattr(maps, "_fetch", lambda *_: payload)
    with pytest.raises(ValidationError):
        maps.driving_metres({"coordinates": [-73, 45]}, {"coordinates": [-72, 46]})
