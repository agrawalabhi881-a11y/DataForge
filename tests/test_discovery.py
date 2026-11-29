from sqlalchemy.orm import sessionmaker

from app.models.data_source import DataSource


def seed_sources(engine):
    with sessionmaker(bind=engine)() as db:
        db.add_all([
            DataSource(
                name="PhishTank URLs",
                platform="PhishTank",
                source_url="https://phishtank.org/",
                dataset_identifier="phishtank-feed",
                domain="phishing",
                source_metadata={},
            ),
            DataSource(
                name="OpenPhish Feed",
                platform="OpenPhish",
                source_url="https://openphish.com/",
                dataset_identifier="openphish-feed",
                domain="phishing",
                source_metadata={},
            ),
            DataSource(
                name="CICIDS2017",
                platform="University of New Brunswick",
                source_url="https://www.unb.ca/cic/datasets/ids-2017.html",
                dataset_identifier="cicids2017",
                domain="attack_logs",
                source_metadata={},
            ),
        ])
        db.commit()


def test_discovery_requires_authentication(client):
    response = client.get("/api/v1/discovery/sources")
    assert response.status_code == 401


def test_discovery_empty_catalogue(api):
    response = api.get("/api/v1/discovery/sources")

    assert response.status_code == 200
    assert response.json() == []


def test_discovery_filters_by_domain(api, engine):
    seed_sources(engine)

    response = api.get(
        "/api/v1/discovery/sources",
        params={"domain": "phishing"},
    )

    assert response.status_code == 200
    sources = response.json()
    assert len(sources) == 2
    assert all(source["domain"] == "phishing" for source in sources)


def test_discovery_search(api, engine):
    seed_sources(engine)

    response = api.get(
        "/api/v1/discovery/sources",
        params={"search": "PhishTank"},
    )

    assert response.status_code == 200
    sources = response.json()
    assert len(sources) == 1
    assert sources[0]["name"] == "PhishTank URLs"


def test_discovery_pagination(api, engine):
    seed_sources(engine)

    response = api.get(
        "/api/v1/discovery/sources",
        params={"limit": 1, "offset": 1},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_discovery_rejects_invalid_domain(api):
    response = api.get(
        "/api/v1/discovery/sources",
        params={"domain": "invalid_domain"},
    )

    assert response.status_code == 422


def test_discovery_search_without_matches(api, engine):
    seed_sources(engine)

    response = api.get(
        "/api/v1/discovery/sources",
        params={"search": "nonexistent_dataset"},
    )

    assert response.status_code == 200
    assert response.json() == []
