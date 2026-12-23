"""Catalog models (M2): plants, pair relations and the beginner glossary.

Field names follow PRD §9.3 / PC-2 and the prototype's CATALOG entries:
sizes are stored as min/max ranges in centimeters, traits and sources are
JSON so new entries do not need schema changes. Root-system fields feed a
later soil cross-section view; they are ranges too and may be approximate
(the `sources` dict says so per plant).
"""

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _


class Plant(models.Model):
    """A species in the curated catalog, at adult size."""

    class Kind(models.TextChoices):
        GARDEN = "garden", _("Jardín")
        HARVEST = "harvest", _("Huerta")

    class Sun(models.TextChoices):
        FULL = "full", _("Sol pleno")
        PARTIAL = "partial", _("Media sombra")
        SHADE = "shade", _("Sombra")

    class Lifecycle(models.TextChoices):
        ANNUAL = "annual", _("Anual")
        BIENNIAL = "biennial", _("Bienal")
        PERENNIAL = "perennial", _("Perenne")
        SHRUB = "shrub", _("Arbusto")
        GRASS = "grass", _("Gramínea")
        CLIMBER = "climber", _("Trepadora")
        TREE = "tree", _("Árbol")

    class Gender(models.TextChoices):
        """Spanish grammatical gender, used by copy helpers (el/la, -o/-a)."""

        M = "m", _("masculino")
        F = "f", _("femenino")

    class RootType(models.TextChoices):
        TAPROOT = "pivotante", _("Raíz pivotante")
        FIBROUS = "fasciculada", _("Raíz fasciculada")
        RHIZOME = "rizoma", _("Rizoma")
        BULB = "bulbo", _("Bulbo")
        TUBEROUS = "tuberosa", _("Raíz tuberosa")

    class LocalFit(models.TextChoices):
        """How it does in Mendoza; blank means nothing special."""

        CONDITIONS = "conditions", _("Posible con condiciones")

    name = models.CharField(_("nombre común"), max_length=80)
    name_en = models.CharField(_("nombre en inglés"), max_length=80, blank=True)
    slug = models.SlugField(unique=True)
    scientific_name = models.CharField(_("nombre científico"), max_length=120, unique=True)
    family = models.CharField(_("familia"), max_length=80)
    kind = models.CharField(max_length=8, choices=Kind.choices)
    g = models.CharField(max_length=1, choices=Gender.choices, default=Gender.M)

    # Adult size as ranges (cm). The prototype uses single values (min=max).
    height_cm_min = models.PositiveSmallIntegerField()
    height_cm_max = models.PositiveSmallIntegerField()
    spread_x_cm_min = models.PositiveSmallIntegerField()
    spread_x_cm_max = models.PositiveSmallIntegerField()
    spread_y_cm_min = models.PositiveSmallIntegerField()
    spread_y_cm_max = models.PositiveSmallIntegerField()
    spacing_cm = models.PositiveSmallIntegerField(
        _("marco de plantación"), help_text=_("Distancia recomendada entre plantas, en cm.")
    )

    sun = models.CharField(max_length=8, choices=Sun.choices)
    water = models.PositiveSmallIntegerField(_("agua 1–10"))
    ph_min = models.DecimalField(max_digits=3, decimal_places=1)
    ph_max = models.DecimalField(max_digits=3, decimal_places=1)
    lifecycle = models.CharField(max_length=10, choices=Lifecycle.choices)

    sowing_months = models.JSONField(
        default=list, blank=True, help_text=_("Meses de siembra, hemisferio sur (1 = enero).")
    )
    days_to_harvest_min = models.PositiveSmallIntegerField(null=True, blank=True)
    days_to_harvest_max = models.PositiveSmallIntegerField(null=True, blank=True)
    default_count = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text=_("Cuántas se suelen plantar juntas (zanahorias, frutillas…)."),
    )

    rarity = models.PositiveSmallIntegerField(default=1)
    color = models.CharField(max_length=7, help_text=_("Color de la huella, en hex (#RRGGBB)."))
    emoji = models.CharField(max_length=8, blank=True)

    # Weather traits from the prototype: lowFruit, heatBolt, frostTender, softLeaf.
    traits = models.JSONField(default=list, blank=True)

    invasive = models.BooleanField(default=False, help_text=_("Se expande por rizomas o semillas."))
    invasive_ar = models.BooleanField(_("invasora en Argentina"), default=False)
    allelopathic = models.BooleanField(_("alelopática"), default=False)
    pollinator = models.BooleanField(_("atrae polinizadores"), default=False)
    native = models.BooleanField(_("nativa"), default=False)

    # Root system, for a later soil cross-section view. Ranges may be
    # approximate; the `sources` dict notes it per plant.
    root_type = models.CharField(max_length=12, choices=RootType.choices, blank=True)
    root_depth_cm_min = models.PositiveSmallIntegerField(null=True, blank=True)
    root_depth_cm_max = models.PositiveSmallIntegerField(null=True, blank=True)
    root_spread_cm_min = models.PositiveSmallIntegerField(null=True, blank=True)
    root_spread_cm_max = models.PositiveSmallIntegerField(null=True, blank=True)

    # demo-v4. Hours of direct sun: below `sun_hours_min` it struggles, from
    # `sun_hours_ideal` it grows and produces well. Null = no data.
    sun_hours_min = models.FloatField(_("horas de sol mínimas"), null=True, blank=True)
    sun_hours_ideal = models.FloatField(_("horas de sol ideales"), null=True, blank=True)
    afternoon_shade_helps = models.BooleanField(
        _("agradece sombra de tarde"),
        default=False,
        help_text=_("En el verano de Cuyo le viene bien la sombra después del mediodía."),
    )
    toxic_people = models.BooleanField(_("tóxica para chicos"), default=False)
    toxic_pets = models.BooleanField(_("tóxica para mascotas"), default=False)
    toxicity_note = models.CharField(_("qué parte es tóxica"), max_length=200, blank=True)

    # Root chemicals that hold back neighbours (walnut juglone). When the
    # radius is set the rules use it, measured from the trunk, and warn only
    # `allelopathy_sensitive` neighbours; without it the old flat rule holds.
    allelopathy_radius_cm = models.PositiveIntegerField(
        _("alcance de la alelopatía (cm)"), null=True, blank=True
    )
    allelopathy_sensitive = models.BooleanField(
        _("sensible a la alelopatía"),
        default=False,
        help_text=_("La frenan las sustancias de raíz de plantas como el nogal."),
    )
    keep_from_walls_cm = models.PositiveSmallIntegerField(
        _("distancia a paredes y caños (cm)"), null=True, blank=True
    )
    # demo-v5: trees take years to reach the adult canopy the plan draws.
    # Null for crops (days_to_harvest says it) and plants without data.
    years_to_adult = models.PositiveSmallIntegerField(
        _("años hasta el tamaño adulto"), null=True, blank=True
    )

    # "Can I grow this here?" Empty means nothing special; CONDITIONS shows
    # `local_tips` as the steps that make it work in Mendoza.
    local_fit = models.CharField(
        _("en Mendoza"), max_length=12, choices=LocalFit.choices, blank=True
    )
    local_tips = models.JSONField(_("cómo lograrlo acá"), default=list, blank=True)

    sources = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.scientific_name})"

    @property
    def art_key(self):
        """Species key in saphi_art: slug of the scientific name without the
        subspecies tail ("Daucus carota subsp. sativus" -> "daucus-carota").
        The "×" hybrid marker becomes "x" ("Fragaria × ananassa" ->
        "fragaria-x-ananassa")."""
        return slugify(self.scientific_name.replace("×", "x")).split("-subsp-")[0]

    @property
    def art_stage(self):
        """The stage a beginner recognizes the plant by: harvest species at
        their harvest (a lettuce head, red tomatoes), garden species in bloom."""
        return "fruto" if self.kind == self.Kind.HARVEST else "flor"

    # Same threshold as saphi_rules' alkaline-soil rule, so the catalog and
    # the sandbox agree on which plants want acid soil.
    ACID_SOIL_PH_MAX = 6.6
    LOCAL_SOIL_PH_MIN = 7.5

    @property
    def needs_acid_soil(self):
        """Acid-loving: struggles in Mendoza's alkaline soil (pH 7.5-8.3)."""
        return float(self.ph_max) < self.ACID_SOIL_PH_MAX

    @property
    def soil_fit(self):
        """How Mendoza's soil (pH 7.5-8.3) suits it: "yes" when its range
        reaches that far, "no" for acid lovers, else "check"."""
        if self.needs_acid_soil:
            return "no"
        return "yes" if float(self.ph_max) >= self.LOCAL_SOIL_PH_MIN else "check"

    @property
    def toxic_label(self):
        """Plain warning for cards and sheets, or "" when it is safe."""
        if self.toxic_people and self.toxic_pets:
            return _("Tóxica para chicos y mascotas")
        if self.toxic_people:
            return _("Tóxica para chicos")
        if self.toxic_pets:
            return _("Tóxica para mascotas")
        return ""

    @property
    def flags(self):
        return {
            "invasive": self.invasive,
            "invasive_ar": self.invasive_ar,
            "allelopathic": self.allelopathic,
            "pollinator": self.pollinator,
            "native": self.native,
        }

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class SavedPlant(models.Model):
    """A plant somebody keeps for later ("Guardar" in the catalog)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_plants"
    )
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="saved_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "plant"], name="unique_saved_plant"),
        ]

    def __str__(self):
        return f"{self.user} · {self.plant.name}"


class PairRelation(models.Model):
    """A known good/bad interaction between two species (unordered pair)."""

    class Kind(models.TextChoices):
        GOOD = "good", _("Buena pareja")
        BAD = "bad", _("Mala pareja")

    class Confidence(models.TextChoices):
        DOCUMENTED = "documented", _("Documentado")
        TRADITIONAL = "traditional", _("Tradicional")

    plant_a = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="relations_as_a")
    plant_b = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="relations_as_b")
    kind = models.CharField(max_length=4, choices=Kind.choices)
    reason = models.TextField()
    confidence = models.CharField(max_length=12, choices=Confidence.choices)
    source = models.CharField(max_length=200, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["plant_a", "plant_b"], name="unique_pair_relation"),
            models.CheckConstraint(
                condition=~Q(plant_a=F("plant_b")), name="pair_relation_distinct_plants"
            ),
        ]

    def __str__(self):
        return f"{self.plant_a.name} ↔ {self.plant_b.name} ({self.get_kind_display()})"

    def save(self, *args, **kwargs):
        # Canonical order so (A, B) and (B, A) cannot both exist.
        if self.plant_a_id and self.plant_b_id and self.plant_a_id > self.plant_b_id:
            self.plant_a, self.plant_b = self.plant_b, self.plant_a
        super().save(*args, **kwargs)

    def other(self, plant):
        """Return the other member of the pair, or None if `plant` is not in it."""
        if plant.pk == self.plant_a_id:
            return self.plant_b
        if plant.pk == self.plant_b_id:
            return self.plant_a
        return None


class GlossaryTerm(models.Model):
    """A plain-language term for gardening beginners (Rioplatense Spanish)."""

    class Category(models.TextChoices):
        SUELO = "suelo", _("Suelo")
        RIEGO = "riego", _("Riego")
        CLIMA = "clima", _("Clima")
        PLANTAS = "plantas", _("Plantas")
        CUIDADOS = "cuidados", _("Cuidados")
        APP = "app", _("La app")

    term = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(unique=True)
    short_definition = models.CharField(
        max_length=200, help_text=_("Una sola idea, en una oración.")
    )
    explanation = models.TextField()
    category = models.CharField(max_length=10, choices=Category.choices)
    aliases = models.JSONField(
        default=list,
        blank=True,
        help_text=_("Otras formas de decirlo; se usan para enlazar términos en textos."),
    )
    related_terms = models.ManyToManyField("self", symmetrical=True, blank=True)
    related_plants = models.ManyToManyField(Plant, blank=True, related_name="glossary_terms")

    class Meta:
        ordering = ["term"]
        verbose_name = _("término del glosario")
        verbose_name_plural = _("términos del glosario")

    def __str__(self):
        return self.term

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.term)
        super().save(*args, **kwargs)
