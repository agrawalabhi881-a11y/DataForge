def test_pipeline_run(api, finished):
    rid = finished.request_id
    request = api.get(f"/api/v1/requests/{rid}").json()
    assert request["status"] == "completed"
    assert request["strategy"] == "real_plus_synthetic"  # fixture has fewer real records; generator fills the gap

    stages = api.get(f"/api/v1/requests/{rid}/stages").json()
    assert [s["stage"] for s in stages] == [
        "requirement_parsing", "source_discovery", "acquisition",
        "data_processing", "strategy_selection", "generation", "dataset_build",
    ]
    assert all(s["status"] == "completed" for s in stages)


def test_cannot_run_twice(api, finished):
    assert api.post(f"/api/v1/requests/{finished.request_id}/run").status_code == 409


def test_cannot_run_cancelled_request(api, make_project, make_request):
    rid = make_request(make_project()["id"])["id"]
    api.post(f"/api/v1/requests/{rid}/cancel")
    assert api.post(f"/api/v1/requests/{rid}/run").status_code == 409


def test_pipeline_creates_a_dataset(api, finished):
    datasets = api.get(f"/api/v1/datasets?request_id={finished.request_id}").json()
    assert len(datasets) == 1
    assert datasets[0]["dataset_code"].startswith("DF_")
    assert datasets[0]["source_type"] == "mixed"
    assert datasets[0]["record_count"] == 50000
    assert datasets[0]["quality_status"] == "validated"

def test_request_fails_when_dataset_quality_is_not_validated(
    api, make_project, make_request, monkeypatch
):
    from app.models.dataset import Dataset
    from app.services import pipeline_service

    project = make_project()
    request = make_request(project["id"])

    def persist_unvalidated_dataset(db, dataset_request):
        db.add(Dataset(
            project_id=dataset_request.project_id,
            request_id=dataset_request.id,
            name="Unvalidated test dataset",
            domain=dataset_request.domain,
            dataset_type=f"{dataset_request.domain}_dataset",
            record_count=1,
            features=[],
            storage_uri="storage/processed/unvalidated.csv",
            file_format="csv",
            stage="processed",
            source_type="synthetic",
            quality_status="failed",
        ))
        db.commit()

    monkeypatch.setattr(pipeline_service, "_execute", persist_unvalidated_dataset)
    response = api.post(f"/api/v1/requests/{request['id']}/run")

    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    datasets = api.get(
        f"/api/v1/datasets?request_id={request['id']}"
    ).json()
    assert len(datasets) == 1
    assert datasets[0]["quality_status"] == "failed"
