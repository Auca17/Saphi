"""Inicio (M4): Hoy panel, 5-day strip, day sheet, Sembrá en mes, Tu zona."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.weather import services
from apps.weather.models import Forecast, PrecautionDone

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


def mkday(zone, offset, **kw):
    base = {
        "zone": zone,
        "date": TODAY + timedelta(days=offset),
        "temperature_max_c": 25.0,
        "temperature_min_c": 10.0,
        "precipitation_mm": 0.0,
        "precipitation_probability": 5,
        "wind_gusts_kmh": 15.0,
        "humidity_min_pct": 50.0,
        "weather_code": 1,
    }
    return Forecast.objects.create(**{**base, **kw})


def calm_week(zone):
    return [mkday(zone, i) for i in range(5)]


@pytest.fixture
def logged_client(client, django_user_model):
    user = django_user_model.objects.create_user("vecina@example.com", onboarding="done")
    client.force_login(user)
    return client, user


@pytest.fixture
def zoned_client(logged_client):
    client, user = logged_client
    user.zone = "capital"
    user.save()
    return client, user


class TestZonePicker:
    def test_missing_zone_shows_picker(self, logged_client):
        client, _ = logged_client
        html = client.get("/inicio/").content.decode()
        assert "Tu zona" in html
        assert 'action="/clima/zona/"' in html
        for zone in ("Capital", "Tunuyán", "Otra"):
            assert f">{zone}<" in html

    def test_set_zone_hides_picker(self, zoned_client):
        client, _ = zoned_client
        html = client.get("/inicio/").content.decode()
        assert "Tu zona" not in html


class TestStrip:
    def test_five_days_with_alert_tag(self, zoned_client):
        client, _ = zoned_client
        mkday("capital", 0)
        mkday("capital", 1, temperature_max_c=35, wind_gusts_kmh=55, humidity_min_pct=10)
        mkday("capital", 2, weather_code=96, precipitation_mm=12)
        mkday("capital", 3)
        mkday("capital", 4, temperature_min_c=1.8)
        html = client.get("/inicio/").content.decode()
        assert 'class="forecast"' in html
        for tag in ("Zonda", "Granizo", "Helada"):
            assert f">{tag}<" in html
        assert 'href="/clima/dia/' in html or "hx-get" in html

    def test_no_forecast_yet_shows_note(self, zoned_client):
        client, _ = zoned_client
        html = client.get("/inicio/").content.decode()
        assert "pronóstico" in html.lower()


class TestDayDetail:
    def test_sheet_explains_alerts_and_advice(self, zoned_client):
        client, _ = zoned_client
        d = mkday(
            "capital",
            1,
            weather_code=96,
            precipitation_probability=70,
            temperature_max_c=26,
            temperature_min_c=14,
        )
        html = client.get(f"/clima/dia/{d.date}/").content.decode()
        assert "Alerta de granizo" in html
        assert "rompe hojas" in html  # ALERT_WHY copy
        assert "26°" in html and "14°" in html
        assert "Qué hacer" in html
        # no plants yet → generic hail advice, never "nothing special"
        assert "malla antigranizo" in html
        assert "no necesitan nada especial" not in html
        assert "Agregá tus plantas" in html

    def test_zonda_day_advises_pots(self, zoned_client):
        client, _ = zoned_client
        d = mkday("capital", 0, temperature_max_c=35, wind_gusts_kmh=55, humidity_min_pct=12)
        html = client.get(f"/clima/dia/{d.date}/").content.decode()
        assert "Alerta de Zonda" in html
        assert "maceta" in html

    def test_day_beyond_day3_warns_uncertainty(self, zoned_client):
        client, _ = zoned_client
        d = mkday("capital", 4)
        html = client.get(f"/clima/dia/{d.date}/").content.decode()
        assert "cambian seguido" in html

    def test_unknown_date_is_404(self, zoned_client):
        client, _ = zoned_client
        assert client.get("/clima/dia/2030-01-01/").status_code == 404

    def test_requires_login(self, client):
        response = client.get(f"/clima/dia/{TODAY}/")
        assert response.status_code == 302

    def test_htmx_returns_partial(self, zoned_client):
        client, _ = zoned_client
        d = mkday("capital", 0)
        html = client.get(f"/clima/dia/{d.date}/", HTTP_HX_REQUEST="true").content.decode()
        assert "<html" not in html and 'id="day-panel"' in html


class TestHoy:
    def test_zonda_precaution_is_listed(self, zoned_client):
        client, _ = zoned_client
        mkday("capital", 0, temperature_max_c=35, wind_gusts_kmh=55, humidity_min_pct=10)
        html = client.get("/inicio/").content.decode()
        assert "Hoy" in html
        assert "Regá temprano" in html

    def test_only_todays_precautions_become_rows(self, zoned_client):
        """Distill: tomorrow's Zonda is a mention in the week line, not a
        task row — 'Hoy' shows only today's items."""
        client, _ = zoned_client
        mkday("capital", 0)
        mkday("capital", 1, temperature_max_c=35, wind_gusts_kmh=55, humidity_min_pct=10)
        html = client.get("/inicio/").content.decode()
        assert "Regá temprano" not in html

    def test_upcoming_alerts_fold_into_the_week_line(self, zoned_client):
        client, _ = zoned_client
        mkday("capital", 0)
        mkday("capital", 1, weather_code=99, precipitation_mm=25)  # granizo mañana
        mkday("capital", 2)
        mkday("capital", 3)
        mkday("capital", 4, temperature_min_c=0.5)  # helada
        html = client.get("/inicio/").content.decode()
        assert "Esta semana:" in html
        assert "granizo mañana" in html
        # each mention links to its day sheet
        d1 = TODAY + timedelta(days=1)
        assert f"/clima/dia/{d1}/" in html

    def test_max_three_then_ver_todas(self, zoned_client, monkeypatch):
        client, _ = zoned_client
        # Stub the spaces seam: hail + frost precautions need real traits.
        monkeypatch.setattr(
            services,
            "user_plant_traits",
            lambda user: [
                services.UserPlant(
                    key="t", name="Tomate", traits=("frostTender",), harvest_space=True
                )
            ],
        )
        mkday("capital", 0, temperature_max_c=34, wind_gusts_kmh=50, humidity_min_pct=10)
        mkday("capital", 1, weather_code=99, precipitation_mm=25)
        mkday("capital", 2, precipitation_mm=10)
        mkday("capital", 3)
        mkday("capital", 4, temperature_min_c=0.5)
        from apps.catalog.models import Plant
        from apps.spaces.models import Placement, Space

        space = Space.objects.create(
            user=zoned_client[1],
            kind=Space.Kind.HARVEST,
            name="Huerta",
            width_cm=300,
            length_cm=400,
        )
        # 4 crops inside their harvest window -> 4 tasks -> 'Ver todas'
        for i, plant in enumerate(Plant.objects.filter(days_to_harvest_min__gt=0)[:4]):
            planted = timezone.localdate() - timedelta(days=plant.days_to_harvest_min)
            Placement.objects.create(
                space=space, plant=plant, x_cm=50 + i * 60, y_cm=50, planted_at=planted
            )
        html = client.get("/inicio/").content.decode()
        assert "Ver todas" in html
        expanded = client.get("/inicio/?tareas=1").content.decode()
        assert "Ver menos" in expanded

    def test_toggle_marks_done_and_back(self, zoned_client):
        client, _ = zoned_client
        mkday("capital", 0, temperature_max_c=35, wind_gusts_kmh=55, humidity_min_pct=10)
        key = f"zonda-{TODAY:%Y-%m-%d}"
        response = client.post(f"/clima/precaucion/{key}/")
        assert response.status_code == 302
        assert PrecautionDone.objects.filter(key=key).exists()
        html = client.get("/inicio/").content.decode()
        assert 'aria-checked="true"' in html
        client.post(f"/clima/precaucion/{key}/")
        assert not PrecautionDone.objects.filter(key=key).exists()


class TestSembra:
    def test_sow_this_month_shows_crops(self, zoned_client):
        client, _ = zoned_client
        from apps.catalog.models import Plant

        month = timezone.localdate().month
        html = client.get("/inicio/").content.decode()
        expected = [p.name for p in Plant.objects.all() if month in (p.sowing_months or [])]
        if expected:
            assert "Sembrá en" in html
            assert expected[0] in html
        else:
            assert "Sembrá en" not in html

    def test_no_overflow_class_structure(self, zoned_client):
        client, _ = zoned_client
        calm_week("capital")
        html = client.get("/inicio/").content.decode()
        for cls in ('class="forecast"', 'class="sow"'):
            assert cls in html
