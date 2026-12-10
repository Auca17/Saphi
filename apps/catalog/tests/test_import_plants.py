"""import_plants management command: CSV import, idempotent by scientific name."""

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.catalog.models import Plant

pytestmark = pytest.mark.django_db

HEADER = (
    "name,scientific_name,family,kind,g,height_cm_min,height_cm_max,"
    "spread_x_cm_min,spread_x_cm_max,spread_y_cm_min,spread_y_cm_max,"
    "spacing_cm,sun,water,ph_min,ph_max,lifecycle,rarity,color"
)

ROW = (
    "Quelité,Atriplex hortensis,Amaranthaceae,harvest,f,80,120,45,60,45,60,"
    "45,full,5,6.0,7.5,annual,1,#7A9A4E"
)


def write_csv(tmp_path, text):
    path = tmp_path / "plants.csv"
    path.write_text(text, encoding="utf-8")
    return str(path)


def import_csv(tmp_path, text, *args):
    return call_command("import_plants", write_csv(tmp_path, text), *args)


class TestImport:
    def test_imports_a_new_row(self, tmp_path):
        before = Plant.objects.count()
        import_csv(tmp_path, f"{HEADER}\n{ROW}\n")
        assert Plant.objects.count() == before + 1
        plant = Plant.objects.get(scientific_name="Atriplex hortensis")
        assert plant.name == "Quelité"
        assert plant.slug == "quelite"
        assert plant.kind == "harvest"
        assert plant.height_cm_max == 120
        assert plant.ph_min == 6.0
        assert plant.lifecycle == "annual"

    def test_extra_columns_are_applied(self, tmp_path):
        header = HEADER + ",sowing_months,traits,native,pollinator,root_type,root_depth_cm_min"
        row = ROW + ",3;4;5,lowFruit,1,1,fasciculada,20"
        import_csv(tmp_path, f"{header}\n{row}\n")
        plant = Plant.objects.get(scientific_name="Atriplex hortensis")
        assert plant.sowing_months == [3, 4, 5]
        assert plant.traits == ["lowFruit"]
        assert plant.native is True
        assert plant.pollinator is True
        assert plant.root_type == "fasciculada"
        assert plant.root_depth_cm_min == 20

    def test_idempotent_by_scientific_name(self, tmp_path):
        text = f"{HEADER}\n{ROW}\n"
        import_csv(tmp_path, text)
        before = Plant.objects.count()
        import_csv(tmp_path, text)
        assert Plant.objects.count() == before

    def test_existing_row_is_updated(self, tmp_path):
        header = "scientific_name,water"
        import_csv(tmp_path, f"{header}\nLavandula angustifolia,9\n")
        assert Plant.objects.get(scientific_name="Lavandula angustifolia").water == 9
        # Untouched fields keep their values.
        assert Plant.objects.get(scientific_name="Lavandula angustifolia").name == "Lavanda"

    def test_dry_run_writes_nothing(self, tmp_path):
        before = Plant.objects.count()
        import_csv(tmp_path, f"{HEADER}\n{ROW}\n", "--dry-run")
        assert Plant.objects.count() == before


class TestRowErrors:
    def test_bad_rows_are_reported_and_good_rows_import(self, tmp_path, capsys):
        bad = "Bad plant,Malformed,,harvest,f,xx,120,45,60,45,60,45,full,5,6.0,7.5,annual,1,#7A9A4E"
        import_csv(tmp_path, f"{HEADER}\n{bad}\n{ROW}\n")
        out = capsys.readouterr()
        assert "Malformed" in out.err
        assert Plant.objects.filter(scientific_name="Atriplex hortensis").exists()
        assert not Plant.objects.filter(scientific_name="Malformed").exists()

    def test_missing_required_fields_are_reported(self, tmp_path, capsys):
        import_csv(tmp_path, "scientific_name,water\nNova planta,3\n")
        err = capsys.readouterr().err
        assert "Nova planta" in err
        assert "name" in err
        assert not Plant.objects.filter(scientific_name="Nova planta").exists()

    def test_bad_choice_is_reported(self, tmp_path, capsys):
        import_csv(tmp_path, "scientific_name,name,kind\nX y,Planta,huertas\n")
        err = capsys.readouterr().err
        assert "kind" in err

    def test_unknown_column_is_fatal(self, tmp_path):
        with pytest.raises(CommandError):
            import_csv(tmp_path, "name,scientific_name,waterr\na,B c,3\n")

    def test_missing_file_is_fatal(self, tmp_path):
        with pytest.raises((CommandError, FileNotFoundError)):
            call_command("import_plants", str(tmp_path / "nope.csv"))

    def test_missing_scientific_name_is_reported(self, tmp_path, capsys):
        import_csv(tmp_path, "name,kind\nSin nombre científico,garden\n")
        err = capsys.readouterr().err
        assert "scientific_name" in err
