from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.models.export import Export
from app.models.lineage import DatasetLineage
from app.models.project import Project
from app.models.quality_report import QualityReport
from app.core.storage import resolve_storage_path, storage_root


def list_datasets(
    db: Session, *, owner_id: int, project_id: int | None, request_id: int | None,
    limit: int, offset: int,
) -> list[Dataset]:
    stmt = (
        select(Dataset)
        .join(Project, Dataset.project_id == Project.id)
        .where(Project.owner_id == owner_id)
    )
    if project_id is not None:
        stmt = stmt.where(Dataset.project_id == project_id)
    if request_id is not None:
        stmt = stmt.where(Dataset.request_id == request_id)
    stmt = stmt.order_by(Dataset.created_at.desc(), Dataset.id.desc())
    return list(db.scalars(stmt.limit(limit).offset(offset)))


def get_owned_dataset(db: Session, *, owner_id: int, dataset_id: int) -> Dataset | None:
    return db.scalar(
        select(Dataset)
        .join(Project, Dataset.project_id == Project.id)
        .where(Dataset.id == dataset_id, Project.owner_id == owner_id)
    )


def latest_quality_report(db: Session, dataset_id: int) -> QualityReport | None:
    return db.scalar(
        select(QualityReport)
        .where(QualityReport.dataset_id == dataset_id)
        .order_by(QualityReport.created_at.desc(), QualityReport.id.desc())
        .limit(1)
    )


def list_lineage(db: Session, dataset_id: int) -> list[DatasetLineage]:
    return list(
        db.scalars(
            select(DatasetLineage)
            .where(DatasetLineage.dataset_id == dataset_id)
            .order_by(DatasetLineage.id)
        )
    )


class NotExportableError(Exception):
    """The dataset has not passed quality validation."""


class ExportSourceError(Exception):
    """The persisted dataset artifact is missing or cannot be read."""


def create_export(db: Session, dataset: Dataset, file_format: str) -> Export:
    if dataset.quality_status != "validated":
        raise NotExportableError(
            f"Dataset is '{dataset.quality_status}', only validated datasets can be exported"
        )
    if not dataset.storage_uri:
        raise ExportSourceError("The dataset has no persisted artifact to export.")

    source = resolve_storage_path(dataset.storage_uri)
    if not source.is_file():
        raise ExportSourceError(f"The persisted dataset file is missing: {source}")

    try:
        import pandas as pd

        source_format = source.suffix.lower().lstrip(".")
        readers = {
            "csv": pd.read_csv,
            "json": lambda path: pd.read_json(path, orient="records"),
            "jsonl": lambda path: pd.read_json(path, orient="records", lines=True),
            "parquet": pd.read_parquet,
            "xlsx": pd.read_excel,
        }
        if source_format not in readers:
            raise ExportSourceError(f"Unsupported source dataset format: {source_format}")
        frame = readers[source_format](source)

        export_root = storage_root() / "exports"
        export_root.mkdir(parents=True, exist_ok=True)
        export_path = export_root / f"{dataset.dataset_code or f'dataset_{dataset.id}'}.{file_format}"
        if file_format == "csv":
            frame.to_csv(export_path, index=False)
        elif file_format == "json":
            frame.to_json(export_path, orient="records", date_format="iso")
        elif file_format == "jsonl":
            frame.to_json(export_path, orient="records", lines=True, date_format="iso")
        elif file_format == "parquet":
            frame.to_parquet(export_path, index=False)
        elif file_format == "xlsx":
            frame.to_excel(export_path, index=False)
        else:
            raise ExportSourceError(f"Unsupported export format: {file_format}")
    except ExportSourceError:
        raise
    except Exception as exc:
        raise ExportSourceError(f"Could not create {file_format} export: {exc}") from exc

    export = Export(
        dataset_id=dataset.id,
        file_format=file_format,
        export_location=export_path.as_posix(),
        status="completed",
        completed_at=datetime.now(timezone.utc),
    )
    db.add(export)
    db.commit()
    db.refresh(export)
    return export


def list_exports(db: Session, dataset_id: int) -> list[Export]:
    return list(
        db.scalars(
            select(Export)
            .where(Export.dataset_id == dataset_id)
            .order_by(Export.created_at.desc(), Export.id.desc())
        )
    )


def get_owned_export(db: Session, *, owner_id: int, export_id: int) -> Export | None:
    return db.scalar(
        select(Export)
        .join(Dataset, Export.dataset_id == Dataset.id)
        .join(Project, Dataset.project_id == Project.id)
        .where(Export.id == export_id, Project.owner_id == owner_id)
    )
