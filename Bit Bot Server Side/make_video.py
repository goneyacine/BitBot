from moviepy import *
from pathlib import Path
import os

# ==========================================================
# FILES
# ==========================================================

SIM_VIDEO = "simulation.mkv"      # or your .mkv if it works
REAL_VIDEO = "robot.mp4"

OUTPUT = "BitBot_LinkedIn.mp4"

MUSIC = "assets/music.mp3"

# ==========================================================
# TIMESTAMPS
# ==========================================================

MOVEMENTS = [
    {
        "title": "FORWARD WALK",
        "sim": (19, 24),
        "real": (0, 10),
    },
    {
        "title": "BACKWARD WALK",
        "sim": (25, 30),
        "real": (10, 17),
    },
]

# ==========================================================
# SETTINGS
# ==========================================================

WIDTH = 1920
HEIGHT = 1080
FPS = 30

# ==========================================================
# LOAD
# ==========================================================

simulation = VideoFileClip(SIM_VIDEO)
robot = VideoFileClip(REAL_VIDEO)

clips = []

# ==========================================================
# HELPERS
# ==========================================================

def fit_clip(clip):
    """
    Resize while preserving aspect ratio and place on a 1920x1080 background.
    """
    clip = clip.resized(width=WIDTH)

    if clip.h > HEIGHT:
        clip = clip.resized(height=HEIGHT)

    bg = ColorClip(
        size=(WIDTH, HEIGHT),
        color=(20, 20, 20),
        duration=clip.duration,
    )

    return CompositeVideoClip(
        [
            bg,
            clip.with_position("center"),
        ],
        size=(WIDTH, HEIGHT),
    )

def title_card(text, duration=1.5):
    bg = ColorClip(
        size=(WIDTH, HEIGHT),
        color=(18,18,18),
        duration=duration,
    )

    title = (
        TextClip(
            text=text,
            font_size=70,
            color="white",
            method="caption",
            size=(WIDTH-200,None),
        )
        .with_duration(duration)
        .with_position("center")
    )

    return CompositeVideoClip([bg, title])

# ==========================================================
# INTRO
# ==========================================================

clips.append(
    title_card(
        "BitBot\nInverse Kinematics + Gait Engine",
        duration=2.5,
    )
)

# ==========================================================
# MAIN
# ==========================================================

for m in MOVEMENTS:

    clips.append(title_card(m["title"],1.3))

    sim = (
        simulation
        .subclipped(*m["sim"])
        .without_audio()
    )

    sim = fit_clip(sim)

    clips.append(sim)

    real = (
        robot
        .subclipped(*m["real"])
    )

    real = fit_clip(real)

    clips.append(real)

# ==========================================================
# OUTRO
# ==========================================================

clips.append(
    title_card(
"""Progress

✓ Inverse Kinematics
✓ Gait Engine
✓ First Walking Prototype

More Coming Soon...
""",
3,
)
)

# ==========================================================
# CONCAT
# ==========================================================

final = concatenate_videoclips(
    clips,
    method="compose",
)

# ==========================================================
# MUSIC (OPTIONAL)
# ==========================================================

if os.path.exists(MUSIC):

    music = (
        AudioFileClip(MUSIC)
        .subclipped(0, final.duration)
        .with_volume_scaled(0.15)
    )

    if final.audio:
        final = final.with_audio(
            CompositeAudioClip(
                [
                    music,
                    final.audio,
                ]
            )
        )
    else:
        final = final.with_audio(music)

# ==========================================================
# EXPORT
# ==========================================================

final.write_videofile(
    OUTPUT,
    codec="libx264",
    audio_codec="aac",
    fps=FPS,
    bitrate="18M",
)