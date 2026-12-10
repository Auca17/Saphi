"""Import or update plants from a CSV file.

Format and semantics are documented in docs/catalog-csv.md: one row per
species, idempotent by `scientific_name`, `--dry-run` validates without
writing, and bad rows are reported with their line number without
stopping the rest of the import.
"""

import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from django.utils.text import slugify

from apps.catalog.models import Plant

INT_FIELDS = {
    "height_cm_min",
    "height_cm_max",
    "spread_x_cm_min",
    "spread_x_cm_max",
    "spread_y_cm_min",
    "spread_y_cm_max",
    "spacing_cm",
    "water",
    "days_to_harvest_min",
    "days_to_harvest_max",
    "default_count",
    "rarity",
    "root_depth_cm_min",
    "root_depth_cm_max",
    "root_spread_cm_min",
    "root_spread_cm_max",
}
DECIMAL_FIELDS = {"ph_min", "ph_max"}
BOOL_FIELDS = {"invasive", "invasive_ar", "allelopathic", "pollinator", "native"}
CHOICE_FIELDS = {
    "kind": Plant.Kind,
    "g": Plant.Gender,
    "sun": Plant.Sun,
    "lifecycle": Plant.Lifecycle,
    "root_type": Plant.RootType,
}
INT_LIST_FIELDS = {"sowing_months"}
STR_LIST_FIELDS = {"traits"}
TEXT_FIELDS = {"name", "name_en", "slug", "scientific_name", "family", "color", "emoji"}
KNOWN_FIELDS = (
    INT_FIELDS
    | DECIMAL_FIELDS
    | BOOL_FIELDS
    | set(CHOICE_FIELDS)
    | INT_LIST_FIELDS
    | STR_LIST_FIELDS
    | TEXT_FIELDS
)

# On create, a row must provide every field the model requires (fields with
# a model default like booleans, JSON lists, slug and emoji may be omitted).
REQUIRED_ON_CREATE = [
    "name",
    "family",
    "kind",
    "height_cm_min",
    "height_cm_max",
    "spread_x_cm_min",
    "spread_x_cm_max",
    "spread_y_cm_min",
    "spread_y_cm_max",
    "spacing_cm",
    "sun",
    "water",
    "ph_min",
    "ph_max",
    "lifecycle",
    "color",
]

TRUTHY = {"1", "true", "si", "sí", "yes", "x"}
FALSY = {"0", "false", "no"}


def _clean_value(column, raw):
    """Convert one CSV cell to the field's type; raise ValueError on bad input."""
    if column in INT_FIELDS:
        return int(raw)
    if column in DECIMAL_FIELDS:
        return Decimal(raw)
    if column in BOOL_FIELDS:
        low = raw.strip().lower()
        if low in TRUTHY:
            return True
        if low in FALSY:
            return False
        raise ValueError(f"valor booleano esperado ({'/'.join(sorted(TRUTHY))}…)")
    if column in CHOICE_FIELDS:
        choices = CHOICE_FIELDS[column]
        if raw in choices.values:
            return raw
        raise ValueError(f"valor inválido; opciones: {', '.join(choices.values)}")
    if column in INT_LIST_FIELDS:
        months = [int(m) for m in raw.split(";") if m.strip()]
        if any(m < 1 or m > 12 for m in months):
            raise ValueError("los meses van de 1 a 12")
        return months
    if column in STR_LIST_FIELDS:
        return [t for t in raw.split(";") if t.strip()]
    return raw.strip()


class Command(BaseCommand):
    help = "Importa o actualiza plantas desde un CSV (ver docs/catalog-csv.md)."

    def add_arguments(self, parser):
        parser.add_argument("csv_path", type=Path)
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Valida e informa sin escribir en la base de datos.",
        )

    def handle(self, csv_path, dry_run, **_opts):
        if not csv_path.is_file():
            raise CommandError(f"No se encontró el archivo: {csv_path}")

        with csv_path.open(newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))

        if not rows:
            raise CommandError("El CSV no tiene filas de datos (¿solo el encabezado?).")

        unknown = set(rows[0]) - KNOWN_FIELDS
        if unknown:
            raise CommandError(
                f"Columnas desconocidas: {', '.join(sorted(unknown))}. Ver docs/catalog-csv.md."
            )

        created = updated = would = 0
        errors = []
        for lineno, row in enumerate(rows, start=2):
            sci = (row.get("scientific_name") or "").strip()
            if not sci:
                errors.append((lineno, "—", "falta scientific_name (obligatoria)"))
                continue

            fields, row_errors = {}, []
            for column, raw in row.items():
                if raw is None or raw.strip() == "":
                    continue  # empty cells never overwrite existing data
                try:
                    fields[column] = _clean_value(column, raw)
                except (ValueError, InvalidOperation) as exc:
                    detail = str(exc).strip("'\"")
                    row_errors.append(f"{column}: {detail or repr(raw)}")
            if row_errors:
                errors.append((lineno, sci, "; ".join(row_errors)))
                continue

            existing = Plant.objects.filter(scientific_name__iexact=sci).first()
            if existing is None:
                missing = [f for f in REQUIRED_ON_CREATE if f not in fields]
                if missing:
                    errors.append(
                        (lineno, sci, f"faltan columnas obligatorias: {', '.join(missing)}")
                    )
                    continue
                fields.setdefault("slug", slugify(fields["name"]))
                if dry_run:
                    would += 1
                else:
                    try:
                        with transaction.atomic():
                            Plant.objects.create(**fields)
                        created += 1
                    except IntegrityError as exc:
                        errors.append((lineno, sci, f"no se pudo crear: {exc}"))
            elif dry_run:
                would += 1
            else:
                for column, value in fields.items():
                    setattr(existing, column, value)
                try:
                    with transaction.atomic():
                        existing.save()
                    updated += 1
                except IntegrityError as exc:
                    errors.append((lineno, sci, f"no se pudo actualizar: {exc}"))

        for lineno, sci, msg in errors:
            self.stderr.write(f"fila {lineno} ({sci}): {msg}")

        verb = "Validadas" if dry_run else "Importadas"
        self.stdout.write(
            f"{verb} {would or created + updated} plantas "
            f"({created} nuevas, {updated} actualizadas); "
            f"{len(errors)} filas con errores."
        )
