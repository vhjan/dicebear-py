"""Static typing checks, run with ``mypy tests/typing`` (see tox.ini, env "lint").

Every ``type: ignore`` marks a line mypy must reject; ``warn_unused_ignores``
fails the run if one of them is accepted after all.
"""

from dicebear import Animation, Avatar, Color, Options, styles

# Accepted: names, lists, weights, Color and Animation.
Avatar(styles.Adventurer(hair_variant="long01", glasses_probability=0), seed="x")
Avatar(styles.Adventurer(hair_variant=["long01", "short02"], hair_color=Color("ff0000", fill="linear")))
Avatar(styles.Adventurer(hair_variant={"long01": 2, "short02": 1}), options=Options(size=64, rotate=(0, 20)))
Avatar(styles.Thumbs(blink_animation=Animation(speed=2), sway_animation=False), options=Options(flip="both"))
Avatar(styles.Bottts)

# Rejected.
styles.Adventurer(hair_variant="lng01")  # type: ignore[arg-type]
styles.Adventurer(hair_variant=["long01", "nope"])  # type: ignore[list-item]
styles.Adventurer(hairVariant="long01")  # type: ignore[call-arg]
styles.Adventurer("long01")  # type: ignore[call-arg, arg-type]
Options(flip="sideways")  # type: ignore[arg-type]
Options(size="big")  # type: ignore[arg-type]
Color("ff0000", fill="conic")  # type: ignore[arg-type]
