"""A tour of dicebear 4. Run it from an empty folder: it writes a few image files.

pip install "dicebear[all]"
"""

import dataclasses
import json

from dicebear import (
    Animation,
    Avatar,
    Color,
    CustomStyle,
    Options,
    OptionsValidationError,
    StyleDefinition,
    styles,
)

# A typed style: your editor completes the options and their values.
avatar = Avatar(
    styles.Adventurer(
        hair_variant=["long01", "short02"],  # the seed picks one of these
        glasses_probability=0,  # never glasses
        hair_color=Color("ac6511", "cb6820", fill="linear"),
    ),
    seed="John Apple",
    options=Options(size=128, background_color="b6e3f4", border_radius=50),
)

print(avatar.svg[:80], "...")
avatar.save("john.svg")
avatar.save("john.png")  # PNG, JPEG and WebP need dicebear[all]
image = avatar.pillow()  # a PIL.Image.Image
print(image.size)

# Avatars are immutable: derive changed copies.
rotated = dataclasses.replace(avatar, options=dataclasses.replace(avatar.options, rotate=(0, 30)))
rotated.save("john-rotated.webp", size=256)

# An animated style.
Avatar(styles.Thumbs(blink_animation=Animation(speed=2)), seed="John", options=Options(animation=True)).save(
    "thumbs.svg"
)

# Choosing at runtime, e.g. from a user's profile settings.
Style = styles.get("pixel-art")
print(styles.names()[:5], len(styles.names()))
print(Style.describe()["components"]["hair"]["variants"][:5])

settings = {"style": "bottts", "seed": "Jane", "options": {"eyesVariant": "bulging", "size": 64}}
stored = json.dumps(Avatar.from_dict(settings).to_dict())  # e.g. in a database
print(stored)
print(Avatar.from_dict(json.loads(stored)).svg == Avatar.from_dict(settings).svg)

# Every invalid option is reported at once, with suggestions.
try:
    Avatar.from_dict({"style": "bottts", "seed": "Jane", "options": {"eyesVariant": "bulgin", "size": 0}})
except OptionsValidationError as error:
    for problem in error.errors:
        print(problem.path, problem.message)

# Any style definition works, including your own JSON files (StyleDefinition.from_file).
definition = StyleDefinition.builtin("initials")
Avatar(CustomStyle(definition, initials_variant="default"), seed="John Apple").save("initials.svg")

# Credit the artist where the license asks for it.
print(styles.Adventurer.meta().attribution)

# Random avatars.
for random_avatar in [Avatar.random(styles.Thumbs) for _ in range(3)]:
    print(random_avatar.seed)
