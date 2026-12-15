"""First-person flight through a field of audio-reactive soap bubbles."""

import audioop
import colorsys
import math
import random
import time

import numpy as np
import pygame


FIELD_RADIUS = 30.0
NEAR_PLANE = 0.3
PALETTE_SIZE = 48
OPACITY_STEPS = 8
SKIN_SIZE = 96
RIM_POINTS = 36
RIM_DIRECTIONS = [
    (math.cos(2 * math.pi * i / RIM_POINTS), math.sin(2 * math.pi * i / RIM_POINTS))
    for i in range(RIM_POINTS)
]
WAVE_TAPER = np.hanning(RIM_POINTS)


def clamp(value, lower=0.0, upper=1.0):
    return max(lower, min(upper, value))


def steering(value):
    # Leave a dead zone for hand tremor when the wheel is centered.
    return math.copysign(clamp((abs(value) - 0.035) / 0.68) ** 1.35, value)


def make_skins():
    """Bake the translucent film and its reflections for each hue."""
    axis = np.linspace(-1.0, 1.0, SKIN_SIZE)
    x, y = np.meshgrid(axis, axis)
    radius = np.hypot(x, y)
    angle = np.arctan2(y, x)
    rim = np.exp(-((radius - 0.94) / 0.050) ** 2)
    inner_band = np.exp(-((radius - 0.83 - 0.035 * np.sin(angle * 3)) / 0.11) ** 2)
    highlight = np.exp(-(((x + 0.36) / 0.26) ** 2 + ((y + 0.64) / 0.075) ** 2))
    reflection = np.exp(-(((x - 0.43) / 0.23) ** 2 + ((y - 0.62) / 0.12) ** 2))
    gloss = np.minimum(0.9, highlight * 0.92 + reflection * 0.38 + rim * 0.17)
    alpha = np.minimum(1.0, 0.045 + rim * 0.59 + inner_band * 0.14
                       + highlight * 0.84 + reflection * 0.26)
    alpha *= np.clip((1.0 - radius) * 45, 0, 1)
    film_hue = 0.12 * np.sin(angle + radius * 9) + 0.09 * np.cos(angle * 2)
    pixels = np.empty((SKIN_SIZE, SKIN_SIZE, 4), dtype=np.uint8)
    skins = []
    for index in range(PALETTE_SIZE):
        hue = index / float(PALETTE_SIZE) + film_hue
        for channel, offset in enumerate((0.0, 4.0, 2.0)):
            primary = np.clip(np.abs((hue * 6 + offset) % 6 - 3) - 1, 0, 1)
            color = 0.28 + 0.70 * primary
            pixels[:, :, channel] = 255 * (color + (1.0 - color) * gloss)
        opacity_levels = []
        for step in range(1, OPACITY_STEPS + 1):
            pixels[:, :, 3] = alpha * 255 * step / OPACITY_STEPS
            surface = pygame.image.fromstring(pixels.tobytes(), (SKIN_SIZE, SKIN_SIZE), 'RGBA')
            opacity_levels.append(surface)
        skins.append(opacity_levels)
    return skins


class Audio:
    def __init__(self):
        self.pcm = None
        self.window = None
        self.sample_rate = 0
        self.bands = ()
        self.level = self.bass = self.kick = self.bass_average = 0.0
        self.targets = (0.0, 0.0, 0.0)
        self.wave = np.zeros(RIM_POINTS)

    def update(self, etc, now, dt):
        pcm = getattr(etc, 'audio_pcm', None)
        if pcm is not None and not getattr(etc, 'trig_button', False):
            if now - pcm[2] > 0.20:
                self.pcm = None
                self.targets = (0.0, 0.0, 0.0)
                self.wave *= math.exp(-dt * 16)
            elif pcm is not self.pcm:
                self.pcm = pcm
                data, (rate, channels, width), _ = pcm
                # ALSA capture is signed 16-bit. WAV files can use other widths.
                if width == 1:
                    data = audioop.bias(data, 1, -128)
                if width != 2:
                    data = audioop.lin2lin(data, width, 2)
                samples = np.frombuffer(data, dtype='<i2').reshape(-1, channels)
                self.analyze(samples.mean(axis=1) / 32768.0, rate)
        else:
            self.pcm = None
            self.analyze(np.asarray(etc.audio_in, dtype=float) / 32768.0, 3675)

        level, bass, treble = self.targets
        attack = max(0.0, bass - self.bass_average * 1.28 - 0.025)
        self.kick = max(self.kick * math.exp(-dt * 9), clamp(attack * 3))
        self.bass_average += (bass - self.bass_average) * (1 - math.exp(-dt * 4))
        self.bass += (bass - self.bass) * (1 - math.exp(-dt * 12))
        self.level += (level - self.level) * (1 - math.exp(-dt * 8))
        return treble

    def analyze(self, samples, rate):
        if len(samples) < 8:
            self.targets = (0.0, 0.0, 0.0)
            self.wave.fill(0.0)
            return
        samples = samples - samples.mean()
        if rate != self.sample_rate or self.window is None or len(self.window) != len(samples):
            self.sample_rate = rate
            self.window = np.hanning(len(samples))
            frequencies = np.fft.rfftfreq(len(samples), 1.0 / rate)
            self.bands = ((frequencies >= 30) & (frequencies <= 155),
                          (frequencies >= 700) & (frequencies <= 5000))
        spectrum = np.abs(np.fft.rfft(samples * self.window)) / self.window.sum()
        bass, treble = [np.linalg.norm(spectrum[band]) for band in self.bands]
        level = clamp(math.sqrt(np.mean(samples ** 2)) * 3.5)
        self.targets = (level, clamp(bass * 5), clamp(treble * 5))
        # Sample a short section of the waveform so the ripples stay readable on the rim.
        end = min(len(samples) - 1, self.sample_rate * 0.012)
        wave = np.interp(np.linspace(0, end, RIM_POINTS), np.arange(len(samples)), samples)
        self.wave = np.clip(wave * 2.6, -1.0, 1.0)


class Travel:
    def __init__(self):
        self.skins = make_skins()
        self.colors = [colorsys.hsv_to_rgb(i / float(PALETTE_SIZE), 0.62, 1.0)
                       for i in range(PALETTE_SIZE)]
        self.audio = Audio()
        self.positions = np.random.uniform(-FIELD_RADIUS, FIELD_RADIUS, (2200, 3))
        self.bubbles = [
            (0.18 + random.random() ** 2.4 * 1.18, random.uniform(-0.26, 0.26),
             i % 3, random.randrange(RIM_POINTS))
            for i in range(len(self.positions))
        ]
        self.yaw = self.pitch = self.yaw_rate = self.pitch_rate = 0.0
        self.hue = self.speed = 0.0
        self.orientation = 1.0
        self.neutral_y = self.neutral_z = 0.0
        self.background = np.array([14.0, 17.0, 24.0])
        self.last_frame = time.time()

    def move(self, etc, dt):
        gravity_x = 2 * etc.knob1 - 1
        gravity_y = 2 * etc.knob2 - 1
        gravity_z = 2 * etc.knob3 - 1
        # The sign of X identifies which end of the phone is on the right.
        if abs(gravity_x) > 0.35:
            self.orientation = math.copysign(1.0, gravity_x)
        wheel = gravity_y * self.orientation
        if pygame.K_w in getattr(etc, 'effect_triggers', ()):
            self.neutral_y, self.neutral_z = wheel, gravity_z
        response = 1 - math.exp(-dt * 10)
        self.yaw_rate += (steering(wheel - self.neutral_y) * 1.45 - self.yaw_rate) * response
        self.pitch_rate += (steering(self.neutral_z - gravity_z) * 1.15 - self.pitch_rate) * response
        self.yaw = (self.yaw + self.yaw_rate * dt) % (2 * math.pi)
        self.pitch = clamp(self.pitch + self.pitch_rate * dt, -1.28, 1.28)
        self.speed += (20 * etc.knob4 ** 1.4 - self.speed) * response
        sy, cy = math.sin(self.yaw), math.cos(self.yaw)
        sp, cp = math.sin(self.pitch), math.cos(self.pitch)
        forward = (sy * cp, sp, cy * cp)
        right = (cy, 0, -sy)
        up = (-sy * sp, cp, -cy * sp)
        self.positions -= np.multiply(forward, self.speed * dt)
        self.positions += FIELD_RADIUS
        self.positions %= FIELD_RADIUS * 2
        self.positions -= FIELD_RADIUS
        return np.array([right, up, forward]).T

    def draw(self, screen, etc):
        now = time.time()
        dt = clamp(now - self.last_frame, 0.0, 0.075)
        self.last_frame = now
        treble = self.audio.update(etc, now, dt)
        self.hue = (self.hue + dt * (0.025 + 0.47 * self.audio.level)) % 1.0

        camera = self.move(etc, dt)
        width, height = screen.get_size()
        focal = height * 0.96
        count = int(380 + (len(self.positions) - 380) * etc.knob5)
        positions = self.positions[:count]
        view = positions.dot(camera)
        distance_squared = np.einsum('ij,ij->i', positions, positions)
        in_range = np.flatnonzero((view[:, 2] > NEAR_PLANE)
                                  & (distance_squared < FIELD_RADIUS ** 2))
        visible = []
        weighted_color = np.zeros(3)
        total_weight = 0.0
        for index in in_range:
            world_radius, starting_hue, kind, phase = self.bubbles[index]
            x, y, depth = view[index]
            scale = focal / depth
            x, y = width * 0.5 + x * scale, height * 0.5 - y * scale
            swell = (self.audio.bass * 0.68, self.audio.kick * 0.95,
                     self.audio.level * 0.16)[kind]
            radius = world_radius * scale * (1 + swell)
            if (radius < 1.3 or x < -radius or x > width + radius
                    or y < -radius or y > height + radius):
                continue
            fade = (clamp((FIELD_RADIUS - math.sqrt(distance_squared[index])) / 6.0)
                    * clamp((height * 0.58 - radius) / (height * 0.23)))
            if fade < 0.025:
                continue
            hue = (starting_hue + self.hue + treble * (0.045 + 0.04 * kind)) % 1.0
            palette_index = int(hue * PALETTE_SIZE)
            color = self.colors[palette_index]
            weight = min(radius, height * 0.12) * fade
            weighted_color += np.multiply(color, weight)
            total_weight += weight
            visible.append((depth, x, y, radius, fade, palette_index, phase))

        if total_weight:
            mean = weighted_color / total_weight
            target = 11 + mean.mean() * 12 + mean * 12
            self.background += (target - self.background) * (1 - math.exp(-dt * 2.8))
        background = tuple(int(value) for value in self.background)
        screen.fill(background)

        visible.sort(reverse=True)
        draw_rim = pygame.draw.aalines if screen.get_bitsize() in (24, 32) else pygame.draw.lines
        for _, x, y, radius, fade, palette_index, phase in visible:
            color = self.colors[palette_index]
            rim_color = tuple(int(base + (channel * 255 - base) * fade * 0.60)
                              for base, channel in zip(background, color))
            center = (int(round(x)), int(round(y)))
            if radius < 5:
                pygame.draw.circle(screen, rim_color, center, max(1, int(radius)), 1)
                continue

            diameter = int(radius * 1.94)
            opacity_index = max(0, int(round(fade * OPACITY_STEPS)) - 1)
            texture = self.skins[palette_index][opacity_index]
            skin = pygame.transform.smoothscale(texture, (diameter, diameter))
            screen.blit(skin, (center[0] - diameter // 2, center[1] - diameter // 2))

            ripple = min(9.0, radius * 0.075)
            rim_radius = radius * 0.93
            points = []
            for index, (dx, dy) in enumerate(RIM_DIRECTIONS):
                # Window the waveform to join the two ends of the loop smoothly.
                sample = (index + phase) % RIM_POINTS
                displacement = self.audio.wave[sample] * WAVE_TAPER[sample] * ripple
                points.append((x + dx * (rim_radius + displacement),
                               y + dy * (rim_radius + displacement)))
            draw_rim(screen, rim_color, True, points)


def setup(screen, etc):
    global travel
    travel = Travel()


def draw(screen, etc):
    travel.draw(screen, etc)
