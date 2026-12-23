"""Spaces and placements (M3): the user's gardens and harvest areas.

Field names follow PRD §9.3 and the prototype's space/plant objects:
positions and sizes are stored in centimeters so the grid cell size can
change without corrupting a layout. Every Space belongs to one user; all
queries go through ``Space.objects.filter(user=…)`` and cross-user access
must return 404 (see views/tests).
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.catalog.models import Plant
from saphi_rules import terrain_area_m2

# Likely soil pH in Mendoza (mostly alkaline), like the prototype's example
# constant. It is an estimate — the Details sheet labels it as such.
MENDOZA_SOIL_PH = 7.8


class Space(models.Model):
    """A garden or harvest area with real dimensions (prototype `space`)."""

    class Kind(models.TextChoices):
        GARDEN = "garden", _("Jardín")
        HARVEST = "harvest", _("Cosecha")

    class Irrigation(models.TextChoices):
        MANGUERA = "manguera", _("Manguera")
        GOTEO = "goteo", _("Goteo")

    class Season(models.TextChoices):
        TODAY = "today", _("Hoy")
        WINTER = "winter", _("Pleno invierno")
        SUMMER = "summer", _("Pleno verano")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="spaces"
    )
    name = models.CharField(_("nombre"), max_length=60)
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.GARDEN)
    width_cm = models.PositiveIntegerField(_("ancho (cm)"))  # prototype `w`
    length_cm = models.PositiveIntegerField(_("largo (cm)"))  # prototype `l`
    depth_cm = models.PositiveSmallIntegerField(
        _("profundidad de tierra (cm)"), null=True, blank=True
    )
    cell_size_cm = models.PositiveSmallIntegerField(default=10)
    # Angle of the space's top edge clockwise from north (PRD north_angle_deg):
    # 0 means the top edge faces north, as the prototype assumes.
    orientation_deg = models.PositiveSmallIntegerField(default=0)
    irrigation = models.CharField(
        max_length=8, choices=Irrigation.choices, default=Irrigation.MANGUERA
    )
    # Season used by the sun/shade checks (prototype `state.season`).
    season = models.CharField(max_length=6, choices=Season.choices, default=Season.TODAY)
    soil_ph = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=MENDOZA_SOIL_PH,
        help_text=_("pH probable del suelo; una estimación hasta que el usuario la mida."),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} ({self.get_kind_display()})"

    @property
    def area_m2(self):
        """The plot's area: the rectangle minus the corners cut off it."""
        cuts = [z for z in self.zones.all() if z.kind == GroundZone.Kind.OUT]
        return terrain_area_m2(self.width_cm, self.length_cm, cuts)

    @property
    def dims_label(self):
        """'4 × 6 m' style label like the prototype's fmtM (es-AR decimals)."""

        def m(cm):
            return f"{cm / 100:.1f}".rstrip("0").rstrip(".").replace(".", ",")

        return f"{m(self.width_cm)} × {m(self.length_cm)} m"


class Placement(models.Model):
    """A plant at a position in a space (prototype `p`); sizes default to the
    catalog adult size when the override fields are left empty."""

    class Stage(models.TextChoices):
        SPROUT = "brote", _("Brote")
        GROWING = "crecimiento", _("Crecimiento")
        FLOWER = "flor", _("Flor")
        MATURE = "fruto", _("Madurez o cosecha")

    class PotShape(models.TextChoices):
        ROUND = "round", _("Redonda")
        RECT = "rect", _("Rectangular")

    space = models.ForeignKey(Space, on_delete=models.CASCADE, related_name="placements")
    # PROTECT: deleting a catalog species must not silently erase a layout.
    plant = models.ForeignKey(Plant, on_delete=models.PROTECT, related_name="placements")
    x_cm = models.PositiveIntegerField()
    y_cm = models.PositiveIntegerField()
    spread_x_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    spread_y_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    height_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    pot_diameter_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    # "" = by the plant's proportions: long plants sit in a long pot
    pot_shape = models.CharField(max_length=5, choices=PotShape.choices, blank=True, default="")
    count = models.PositiveSmallIntegerField(null=True, blank=True)
    planted_at = models.DateField(null=True, blank=True)
    # The stage its owner set by eye ("" = estimated from planted_at) and the
    # day they set or confirmed it, which starts the "¿ya pasó a …?" clock.
    stage = models.CharField(max_length=11, choices=Stage.choices, blank=True, default="")
    stage_set_at = models.DateField(null=True, blank=True)
    notes = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.plant.name} en {self.space.name}"

    @property
    def sx(self):
        return self.plant.spread_x_cm_max if self.spread_x_cm is None else self.spread_x_cm

    @property
    def sy(self):
        return self.plant.spread_y_cm_max if self.spread_y_cm is None else self.spread_y_cm

    @property
    def h(self):
        return self.plant.height_cm_max if self.height_cm is None else self.height_cm

    @property
    def how_many(self):
        """Plants in this box: the owner's number, else the usual for a row."""
        return self.count if self.count is not None else self.plant.default_count

    @property
    def potted(self):
        return bool(self.pot_diameter_cm)

    @property
    def pot_round(self):
        if self.pot_shape:
            return self.pot_shape == self.PotShape.ROUND
        return abs(self.sx - self.sy) <= max(self.sx, self.sy) * 0.15


class ShadeObject(models.Model):
    """A shade the user draws on the plan (demo-v4 S7, S7b): a wall, a
    roof or eave, a neighbour's tree, or a shade cloth.

    Solid kinds (wall, roof, tree) are their own footprint plus a height;
    the rules engine computes their shadow hour by hour from the sun, so it
    moves through the day. They may stick out of the bed (a medianera on
    its side, the neighbour's tree): x/y can be negative. A shade cloth is
    the ground under it, the hours it is up (to_hour exclusive) and
    `blocks_pct`, the figure it is sold by (35/50/65/80 %). Scoped through
    ``space.user``.
    """

    class Kind(models.TextChoices):
        WALL = "wall", _("Pared")
        ROOF = "roof", _("Techo o alero")
        TREE = "tree", _("Árbol del vecino")
        CLOTH = "cloth", _("Media sombra")

    CLOTH_PRESETS = (35, 50, 65, 80)
    SOLID = ("wall", "roof", "tree")
    DEFAULT_HEIGHT_CM = {"wall": 250, "roof": 300, "tree": 600}

    space = models.ForeignKey(Space, on_delete=models.CASCADE, related_name="shades")
    kind = models.CharField(max_length=5, choices=Kind.choices)
    x_cm = models.IntegerField()
    y_cm = models.IntegerField()
    width_cm = models.PositiveIntegerField()
    length_cm = models.PositiveIntegerField()
    # cloth only; solid kinds keep 0-24 (their shadow follows the sun)
    from_hour = models.PositiveSmallIntegerField(default=0)
    to_hour = models.PositiveSmallIntegerField(default=24)
    blocks_pct = models.PositiveSmallIntegerField(default=100)
    height_cm = models.PositiveSmallIntegerField(null=True, blank=True)  # solid kinds
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.get_kind_display()} en {self.space.name}"


class GroundZone(models.Model):
    """A patch of the plan that is not plain soil: what makes a rectangle
    look like the real plot. "Fuera del terreno" cuts a corner off (an L);
    a pool, a patio, a path or the house take ground away; a planter puts
    soil back. Always inside the space's rectangle. Scoped through
    ``space.user``; the kinds match saphi_rules.ZONE_KINDS.
    """

    class Kind(models.TextChoices):
        OUT = "out", _("Fuera del terreno")
        POOL = "pool", _("Pileta")
        DECK = "deck", _("Patio o losa")
        PATH = "path", _("Camino")
        BUILD = "build", _("Casa o quincho")
        BED = "bed", _("Cantero")

    CAN_BE_ROUND = ("pool", "deck", "bed")

    space = models.ForeignKey(Space, on_delete=models.CASCADE, related_name="zones")
    kind = models.CharField(max_length=5, choices=Kind.choices)
    x_cm = models.PositiveIntegerField()
    y_cm = models.PositiveIntegerField()
    width_cm = models.PositiveIntegerField()
    length_cm = models.PositiveIntegerField()
    round = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.get_kind_display()} en {self.space.name}"


class HarvestEntry(models.Model):
    """One logged harvest on a placement (PRD CR-11, harvest milestone).

    Only date is required — amount and note are optional so the log stays
    a two-tap action. User scoping goes through ``placement.space.user``;
    there is no user FK on purpose. Deleting the placement cascades, so a
    removed plant takes its log with it.
    """

    class Unit(models.TextChoices):
        UNIDADES = "unidades", _("unidades")
        G = "g", _("g")
        KG = "kg", _("kg")
        ATADOS = "atados", _("atados")

    placement = models.ForeignKey(Placement, on_delete=models.CASCADE, related_name="harvests")
    date = models.DateField(_("fecha"))
    amount = models.DecimalField(
        _("cantidad"), max_digits=8, decimal_places=2, null=True, blank=True
    )
    unit = models.CharField(_("unidad"), max_length=10, choices=Unit.choices, default=Unit.UNIDADES)
    note = models.CharField(_("nota"), max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.plant_name} · {self.date}"

    @property
    def plant_name(self):
        return self.placement.plant.name


class IssueSighting(models.Model):
    """A rule-engine issue seen on a space (PRD CR-2).

    The engine is pure — it recomputes issues from scratch and can't tell
    how long one has been sitting there. Sightings persist the first and
    last day each issue key was seen, so Inicio can nag honestly about
    problems left unresolved for a week. A key that stops appearing is
    pruned: a fixed issue can't nag forever.
    """

    space = models.ForeignKey(Space, on_delete=models.CASCADE, related_name="issue_sightings")
    key = models.CharField(max_length=64)  # "<kind>:<a_pk>:<b_pk>" from engine dicts
    type_label = models.CharField(_("tipo"), max_length=60)
    first_seen = models.DateField()
    last_seen = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["space", "key"], name="unique_issue_sighting"),
        ]

    def __str__(self):
        return f"{self.type_label} en {self.space.name}"


class CareTaskState(models.Model):
    """Done/snooze state for a care task on Inicio (PRD CR-2).

    `key` identifies the derived task (e.g. "sow-tomate-202503",
    "plant-42", "issue-7"), so the state survives whatever produced it.
    `done_at` toggles the check; `snoozed_until` hides the task for the
    rest of the day without pretending it was resolved.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="care_task_states"
    )
    key = models.CharField(max_length=80)
    done_at = models.DateTimeField(null=True, blank=True)
    snoozed_until = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "key"], name="unique_care_task_state"),
        ]

    def __str__(self):
        return f"{self.user} · {self.key}"
