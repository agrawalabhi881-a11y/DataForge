def _dataset_id(api):
    rows = api.get("/api/v1/datasets").json()
    assert rows
    return rows[0]["id"]


def test_dataset_profile_reads_persisted_records(api, finished):
    dataset_id = _dataset_id(api)
    response = api.get(f"/api/v1/analytics/datasets/{dataset_id}/profile")
    assert response.status_code == 200
    payload = response.json()
    assert payload["dataset_id"] == dataset_id
    assert payload["record_count"] > 0
    assert payload["columns"]
    assert "checks" in payload["validation"]
    assert "preview" in payload


def test_dataset_profile_is_scoped_to_current_user(api, login, users, finished):
    dataset_id = _dataset_id(api)
    login(users.bob)
    response = api.get(f"/api/v1/analytics/datasets/{dataset_id}/profile")
    assert response.status_code == 404


def test_dataset_comparison_requires_two_distinct_owned_datasets(api, finished):
    dataset_id = _dataset_id(api)
    response = api.get(
        "/api/v1/analytics/compare",
        params={"left_id": dataset_id, "right_id": dataset_id},
    )
    assert response.status_code == 422
